"""
Local development runner — mocks AWS with moto so no credentials needed.
Usage:  python run_local.py
"""

import os
os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "fake")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "fake")
os.environ.setdefault("DYNAMODB_POLLS_TABLE", "cloudpoll-polls")
os.environ.setdefault("DYNAMODB_VOTES_TABLE", "cloudpoll-votes")
os.environ.setdefault("S3_BUCKET", "cloudpoll-data")

from moto import mock_dynamodb, mock_s3
import boto3

# Start mocks — must happen before the app imports boto3 clients
dynamodb_mock = mock_dynamodb()
s3_mock = mock_s3()
dynamodb_mock.start()
s3_mock.start()

# Provision tables and bucket in the mock
def _setup():
    region = "us-east-1"
    client = boto3.client("dynamodb", region_name=region)

    client.create_table(
        TableName="cloudpoll-polls",
        KeySchema=[{"AttributeName": "poll_id", "KeyType": "HASH"}],
        AttributeDefinitions=[{"AttributeName": "poll_id", "AttributeType": "S"}],
        BillingMode="PAY_PER_REQUEST",
    )

    client.create_table(
        TableName="cloudpoll-votes",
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

    boto3.client("s3", region_name=region).create_bucket(Bucket="cloudpoll-data")
    print("[mock] DynamoDB tables and S3 bucket ready.")

_setup()

from app import app

if __name__ == "__main__":
    print("[mock] Running with moto — no AWS credentials needed.")
    print("[mock] Open http://localhost:5000 or use the Vite proxy at http://localhost:5173")
    app.run(port=5000, debug=True)
