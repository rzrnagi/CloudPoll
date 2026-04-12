import time
import shortuuid
from boto3.dynamodb.conditions import Key
from app.db import get_polls_table, get_votes_table, S3_BUCKET, get_s3
import json


POLL_TTL_SECONDS = 7 * 24 * 60 * 60  # 7 days


def create_poll(question: str, options: list, creator_ip: str) -> dict:
    poll_id = shortuuid.uuid()[:8].lower()
    now = int(time.time())
    item = {
        "poll_id": poll_id,
        "question": question,
        "options": options,
        "created_at": now,
        "expires_at": now + POLL_TTL_SECONDS,
        "creator_ip": creator_ip,
        "active": True,
    }
    get_polls_table().put_item(Item=item)
    return item


def get_poll(poll_id: str) -> dict | None:
    resp = get_polls_table().get_item(Key={"poll_id": poll_id})
    return resp.get("Item")


def cast_vote(poll_id: str, option_index: int, voter_ip: str) -> dict:
    vote_id = shortuuid.uuid()
    now = int(time.time())
    item = {
        "vote_id": vote_id,
        "poll_id": poll_id,
        "option_index": option_index,
        "voter_ip": voter_ip,
        "timestamp": now,
        "flagged": False,
    }
    get_votes_table().put_item(Item=item)
    return item


def get_votes_for_poll(poll_id: str) -> list:
    resp = get_votes_table().query(
        IndexName="poll_id-index",
        KeyConditionExpression=Key("poll_id").eq(poll_id),
    )
    return resp.get("Items", [])


def tally_votes(poll_id: str, options: list) -> dict:
    votes = get_votes_for_poll(poll_id)
    counts = {i: 0 for i in range(len(options))}
    for vote in votes:
        if not vote.get("flagged"):
            idx = int(vote["option_index"])
            if idx in counts:
                counts[idx] += 1
    total = sum(counts.values())
    return {
        "counts": counts,
        "total": total,
        "options": options,
    }


def get_analytics_from_s3(poll_id: str) -> dict | None:
    try:
        resp = get_s3().get_object(Bucket=S3_BUCKET, Key=f"analytics/{poll_id}.json")
        return json.loads(resp["Body"].read())
    except Exception:
        return None
