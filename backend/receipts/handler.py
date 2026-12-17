import json
import os
import uuid
import boto3

RECEIPTS_BUCKET = os.environ.get("RECEIPTS_BUCKET", "")
s3_client = boto3.client("s3")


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


def _get_user_id(event):
    return event.get("requestContext", {}).get("authorizer", {}).get("claims", {}).get("sub")


def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    user_id = _get_user_id(event)
    if not user_id:
        return _response(401, {"error": "Unauthorized"})

    try:
        if method == "POST":
            body = json.loads(event.get("body") or "{}")
            filename = body.get("filename", "receipt.jpg")
            content_type = body.get("content_type", "image/jpeg")
            safe_name = f"{uuid.uuid4().hex[:8]}-{filename.replace(' ', '_')}"
            key = f"receipts/{user_id}/{safe_name}"

            upload_url = s3_client.generate_presigned_url(
                ClientMethod="put_object",
                Params={
                    "Bucket": RECEIPTS_BUCKET,
                    "Key": key,
                    "ContentType": content_type,
                },
                ExpiresIn=300,
            )
            return _response(200, {"upload_url": upload_url, "receipt_key": key})

        if method == "GET":
            params = event.get("queryStringParameters") or {}
            key = params.get("key", "")
            # Ensure users can only access their own receipts
            if not key.startswith(f"receipts/{user_id}/"):
                return _response(403, {"error": "Forbidden"})

            download_url = s3_client.generate_presigned_url(
                ClientMethod="get_object",
                Params={"Bucket": RECEIPTS_BUCKET, "Key": key},
                ExpiresIn=300,
            )
            return _response(200, {"download_url": download_url})

        return _response(405, {"error": f"Method {method} not allowed"})

    except Exception as exc:
        print(f"Error in receipts handler: {exc}")
        return _response(500, {"error": "Internal server error"})