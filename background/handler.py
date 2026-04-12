"""
Background Lambda — deployed directly (NOT via Zappa).
Triggered every 5 minutes by a CloudWatch Events (EventBridge) rule.

Responsibilities:
  1. Spam/anomaly detection — flag votes from IPs that voted more than once per poll
  2. Analytics aggregation — write per-poll summary JSON to S3
  3. Expired poll cleanup — remove votes for polls past their TTL
"""

import os
import json
import time
import boto3
from collections import defaultdict
from boto3.dynamodb.conditions import Attr

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
POLLS_TABLE = os.environ.get("DYNAMODB_POLLS_TABLE", "cloudpoll-polls")
VOTES_TABLE = os.environ.get("DYNAMODB_VOTES_TABLE", "cloudpoll-votes")
S3_BUCKET = os.environ.get("S3_BUCKET", "cloudpoll-data")

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
s3 = boto3.client("s3", region_name=AWS_REGION)


def get_all_active_polls() -> list:
    table = dynamodb.Table(POLLS_TABLE)
    now = int(time.time())
    resp = table.scan(FilterExpression=Attr("expires_at").gt(now))
    return resp.get("Items", [])


def get_votes_for_poll(poll_id: str) -> list:
    table = dynamodb.Table(VOTES_TABLE)
    from boto3.dynamodb.conditions import Key
    resp = table.query(
        IndexName="poll_id-index",
        KeyConditionExpression=Key("poll_id").eq(poll_id),
    )
    return resp.get("Items", [])


def flag_duplicate_votes(poll_id: str, votes: list) -> int:
    """Flag votes where the same IP voted more than once on the same poll."""
    table = dynamodb.Table(VOTES_TABLE)
    ip_votes = defaultdict(list)
    for vote in votes:
        ip_votes[vote["voter_ip"]].append(vote)

    flagged_count = 0
    for ip, ip_vote_list in ip_votes.items():
        if len(ip_vote_list) > 1:
            # Keep the first vote, flag the rest
            for duplicate in sorted(ip_vote_list, key=lambda v: v["timestamp"])[1:]:
                if not duplicate.get("flagged"):
                    table.update_item(
                        Key={"vote_id": duplicate["vote_id"]},
                        UpdateExpression="SET flagged = :t",
                        ExpressionAttributeValues={":t": True},
                    )
                    flagged_count += 1

    return flagged_count


def build_analytics(poll: dict, votes: list) -> dict:
    options = poll["options"]
    counts = defaultdict(int)
    flagged = 0
    votes_by_hour = defaultdict(int)

    for vote in votes:
        if vote.get("flagged"):
            flagged += 1
            continue
        idx = int(vote["option_index"])
        counts[idx] += 1
        hour_bucket = int(vote["timestamp"]) // 3600 * 3600
        votes_by_hour[hour_bucket] += 1

    total = sum(counts.values())
    return {
        "poll_id": poll["poll_id"],
        "question": poll["question"],
        "options": options,
        "counts": {str(k): v for k, v in counts.items()},
        "total": total,
        "flagged_votes": flagged,
        "votes_by_hour": {str(k): v for k, v in sorted(votes_by_hour.items())},
        "generated_at": int(time.time()),
    }


def write_analytics_to_s3(poll_id: str, analytics: dict):
    s3.put_object(
        Bucket=S3_BUCKET,
        Key=f"analytics/{poll_id}.json",
        Body=json.dumps(analytics, indent=2),
        ContentType="application/json",
    )


def delete_orphan_votes(all_poll_ids: set):
    """Remove votes for polls that no longer exist (expired + deleted by TTL)."""
    table = dynamodb.Table(VOTES_TABLE)
    resp = table.scan(ProjectionExpression="vote_id, poll_id")
    orphans = [v for v in resp.get("Items", []) if v["poll_id"] not in all_poll_ids]

    with table.batch_writer() as batch:
        for vote in orphans:
            batch.delete_item(Key={"vote_id": vote["vote_id"]})

    return len(orphans)


def handler(event, context):
    print("Background Lambda starting...")
    polls = get_all_active_polls()
    active_poll_ids = {p["poll_id"] for p in polls}

    total_flagged = 0
    total_analytics = 0

    for poll in polls:
        poll_id = poll["poll_id"]
        votes = get_votes_for_poll(poll_id)

        flagged = flag_duplicate_votes(poll_id, votes)
        total_flagged += flagged

        # Re-fetch votes after flagging so analytics reflect clean data
        votes = get_votes_for_poll(poll_id)
        analytics = build_analytics(poll, votes)
        write_analytics_to_s3(poll_id, analytics)
        total_analytics += 1

    orphans_deleted = delete_orphan_votes(active_poll_ids)

    summary = {
        "polls_processed": len(polls),
        "votes_flagged": total_flagged,
        "analytics_written": total_analytics,
        "orphan_votes_deleted": orphans_deleted,
        "run_at": int(time.time()),
    }
    print(json.dumps(summary))
    return summary
