#!/bin/bash
# One-time IAM role and S3 bucket setup
set -e

ROLE_NAME="cloudpoll-lambda-role"
REGION="us-east-1"
S3_BUCKET="cloudpoll-data"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)

echo "==> Creating IAM role for Lambda..."
aws iam create-role \
    --role-name "$ROLE_NAME" \
    --assume-role-policy-document '{
        "Version": "2012-10-17",
        "Statement": [{
            "Effect": "Allow",
            "Principal": {"Service": "lambda.amazonaws.com"},
            "Action": "sts:AssumeRole"
        }]
    }' 2>/dev/null || echo "Role already exists."

echo "==> Attaching policies..."
aws iam attach-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-arn "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"

aws iam put-role-policy \
    --role-name "$ROLE_NAME" \
    --policy-name "cloudpoll-access" \
    --policy-document "{
        \"Version\": \"2012-10-17\",
        \"Statement\": [
            {
                \"Effect\": \"Allow\",
                \"Action\": [\"dynamodb:*\"],
                \"Resource\": [
                    \"arn:aws:dynamodb:$REGION:$ACCOUNT_ID:table/cloudpoll-*\"
                ]
            },
            {
                \"Effect\": \"Allow\",
                \"Action\": [\"s3:GetObject\", \"s3:PutObject\", \"s3:DeleteObject\", \"s3:ListBucket\"],
                \"Resource\": [
                    \"arn:aws:s3:::$S3_BUCKET\",
                    \"arn:aws:s3:::$S3_BUCKET/*\"
                ]
            }
        ]
    }"

echo "==> Creating S3 bucket..."
aws s3 mb "s3://$S3_BUCKET" --region "$REGION" 2>/dev/null || echo "Bucket already exists."

echo "==> Done."
