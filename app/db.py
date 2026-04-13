import os
import boto3
from botocore.exceptions import ClientError

AWS_REGION = os.environ.get("AWS_REGION", "us-east-1")
POLLS_TABLE = os.environ.get("DYNAMODB_POLLS_TABLE", "cloudpoll-polls")
VOTES_TABLE = os.environ.get("DYNAMODB_VOTES_TABLE", "cloudpoll-votes")
S3_BUCKET = os.environ.get("S3_BUCKET", "cloudpoll-data")

_dynamodb = None
_s3 = None


def get_dynamodb():
    global _dynamodb
    if _dynamodb is None:
        _dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    return _dynamodb


def get_s3():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3", region_name=AWS_REGION)
    return _s3


def get_polls_table():
    return get_dynamodb().Table(POLLS_TABLE)


def get_votes_table():
    return get_dynamodb().Table(VOTES_TABLE)


def create_tables_if_not_exist():
    """Run once locally to provision DynamoDB tables."""
    client = boto3.client("dynamodb", region_name=AWS_REGION)

    existing = client.list_tables()["TableNames"]

    if POLLS_TABLE not in existing:
        client.create_table(
            TableName=POLLS_TABLE,
            KeySchema=[{"AttributeName": "poll_id", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "poll_id", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        client.get_waiter("table_exists").wait(TableName=POLLS_TABLE)
        # Enable TTL for auto-expiry
        client.update_time_to_live(
            TableName=POLLS_TABLE,
            TimeToLiveSpecification={"Enabled": True, "AttributeName": "expires_at"},
        )

    if VOTES_TABLE not in existing:
        client.create_table(
            TableName=VOTES_TABLE,
            KeySchema=[{"AttributeName": "vote_id", "KeyType": "HASH"}],
            AttributeDefinitions=[
                {"AttributeName": "vote_id", "AttributeType": "S"},
                {"AttributeName": "poll_id", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "poll_id-index",
                    "KeySchema": [{"AttributeName": "poll_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
