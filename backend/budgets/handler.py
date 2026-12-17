import json
import os
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "expense-ai-dev-table")
dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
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

    pk = f"USER#{user_id}"

    try:
        if method == "GET":
            params = event.get("queryStringParameters") or {}
            month = params.get("month")
            prefix = f"BUDGET#{month}#" if month else "BUDGET#"

            res = table.query(
                KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with(prefix)
            )
            return _response(200, {"items": res.get("Items", [])})

        body = json.loads(event.get("body") or "{}")

        if method == "POST":
            month = body.get("month")
            category = body.get("category")
            limit_amount = Decimal(str(body.get("limit_amount", 0)))
            if not month or not category:
                return _response(400, {"error": "month and category are required"})

            item = {
                "PK": pk,
                "SK": f"BUDGET#{month}#{category}",
                "month": month,
                "category": category,
                "limit_amount": limit_amount,
            }
            table.put_item(Item=item)
            return _response(201, {"message": "Budget saved", "item": item})

        if method == "DELETE":
            params = event.get("queryStringParameters") or {}
            sk = params.get("sk") or body.get("SK")
            if not sk or not sk.startswith("BUDGET#"):
                return _response(400, {"error": "Valid sk is required"})

            table.delete_item(Key={"PK": pk, "SK": sk})
            return _response(200, {"message": "Budget deleted"})

        return _response(405, {"error": f"Method {method} not allowed"})

    except Exception as exc:
        print(f"Error in budgets handler: {exc}")
        return _response(500, {"error": "Internal server error"})