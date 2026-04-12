#!/bin/bash
# Deploy the background Lambda function directly (not via Zappa)
# Run this once from your local machine with AWS credentials configured.

set -e

FUNCTION_NAME="cloudpoll-background"
REGION="us-east-1"
ROLE_NAME="cloudpoll-lambda-role"
S3_BUCKET="cloudpoll-data"
POLLS_TABLE="cloudpoll-polls"
VOTES_TABLE="cloudpoll-votes"

echo "==> Packaging background Lambda..."
cd "$(dirname "$0")"
zip -r background.zip handler.py

echo "==> Checking if Lambda function exists..."
if aws lambda get-function --function-name "$FUNCTION_NAME" --region "$REGION" 2>/dev/null; then
    echo "==> Updating existing Lambda function..."
    aws lambda update-function-code \
        --function-name "$FUNCTION_NAME" \
        --zip-file fileb://background.zip \
        --region "$REGION"
else
    echo "==> Getting IAM role ARN..."
    ROLE_ARN=$(aws iam get-role --role-name "$ROLE_NAME" --query "Role.Arn" --output text)

    echo "==> Creating Lambda function..."
    aws lambda create-function \
        --function-name "$FUNCTION_NAME" \
        --runtime python3.9 \
        --role "$ROLE_ARN" \
        --handler handler.handler \
        --zip-file fileb://background.zip \
        --timeout 120 \
        --memory-size 128 \
        --environment "Variables={
            AWS_REGION=$REGION,
            DYNAMODB_POLLS_TABLE=$POLLS_TABLE,
            DYNAMODB_VOTES_TABLE=$VOTES_TABLE,
            S3_BUCKET=$S3_BUCKET
        }" \
        --region "$REGION"
fi

echo "==> Creating/updating EventBridge rule to run every 5 minutes..."
RULE_ARN=$(aws events put-rule \
    --name "cloudpoll-background-trigger" \
    --schedule-expression "rate(5 minutes)" \
    --state ENABLED \
    --region "$REGION" \
    --query "RuleArn" --output text)

FUNCTION_ARN=$(aws lambda get-function \
    --function-name "$FUNCTION_NAME" \
    --region "$REGION" \
    --query "Configuration.FunctionArn" --output text)

echo "==> Granting EventBridge permission to invoke Lambda..."
aws lambda add-permission \
    --function-name "$FUNCTION_NAME" \
    --statement-id "EventBridgeInvoke" \
    --action "lambda:InvokeFunction" \
    --principal "events.amazonaws.com" \
    --source-arn "$RULE_ARN" \
    --region "$REGION" 2>/dev/null || true

echo "==> Attaching Lambda as EventBridge target..."
aws events put-targets \
    --rule "cloudpoll-background-trigger" \
    --targets "Id=1,Arn=$FUNCTION_ARN" \
    --region "$REGION"

rm -f background.zip
echo "==> Done. Background Lambda deployed and scheduled every 5 minutes."
