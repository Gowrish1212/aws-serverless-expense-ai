import csv
import io
import json
import os
from datetime import datetime, timezone
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "expense-ai-dev-table")
RECEIPTS_BUCKET = os.environ.get("RECEIPTS_BUCKET", "")
REPORTS_QUEUE = os.environ.get("REPORTS_QUEUE", "")

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
s3_client = boto3.client("s3")
sqs_client = boto3.client("sqs")


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
        },
        "body": json.dumps(body),
    }


def _generate_csv_report(user_id, month):
    pk = f"USER#{user_id}"
    res = table.query(
        KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with(f"TX#{month}")
    )
    items = res.get("Items", [])

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Type", "Category", "Description", "Amount (INR)"])
    for item in items:
        writer.writerow([
            item.get("date", ""),
            item.get("tx_type", ""),
            item.get("category", ""),
            item.get("description", ""),
            str(item.get("amount", 0)),
        ])

    report_key = f"reports/{user_id}/expense-report-{month}.csv"
    s3_client.put_object(
        Bucket=RECEIPTS_BUCKET,
        Key=report_key,
        Body=output.getvalue().encode("utf-8"),
        ContentType="text/csv",
    )
    return report_key


def lambda_handler(event, context):
    # Case 1: Triggered asynchronously by SQS (from EventBridge or user request)
    if "Records" in event:
        for record in event["Records"]:
            payload = json.loads(record.get("body", "{}"))
            user_id = payload.get("user_id")
            month = payload.get("month") or datetime.now(timezone.utc).strftime("%Y-%m")
            if user_id:
                key = _generate_csv_report(user_id, month)
                print(f"Generated report: {key}")
        return {"status": "processed"}

    # Case 2: Triggered synchronously by API Gateway
    method = event.get("httpMethod", "")
    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    user_id = claims.get("sub")
    if not user_id:
        return _response(401, {"error": "Unauthorized"})

    try:
        if method == "POST":
            body = json.loads(event.get("body") or "{}")
            month = body.get("month") or datetime.now(timezone.utc).strftime("%Y-%m")

            # Enqueue async job to SQS
            sqs_client.send_message(
                QueueUrl=REPORTS_QUEUE,
                MessageBody=json.dumps({"user_id": user_id, "month": month}),
            )
            return _response(202, {
                "message": "Report job queued",
                "report_key": f"reports/{user_id}/expense-report-{month}.csv",
            })

        if method == "GET":
            params = event.get("queryStringParameters") or {}
            month = params.get("month") or datetime.now(timezone.utc).strftime("%Y-%m")
            report_key = f"reports/{user_id}/expense-report-{month}.csv"

            # Generate fresh report on demand if requested directly
            _generate_csv_report(user_id, month)

            download_url = s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": RECEIPTS_BUCKET, "Key": report_key},
                ExpiresIn=300,
            )
            return _response(200, {"download_url": download_url, "report_key": report_key})

        return _response(405, {"error": f"Method {method} not allowed"})

    except Exception as exc:
        print(f"Error in reports handler: {exc}")
        return _response(500, {"error": "Internal server error"})