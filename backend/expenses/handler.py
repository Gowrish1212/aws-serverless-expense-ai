import json
import os
import uuid
from datetime import datetime, timezone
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
            "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def _get_user_id(event):
    claims = event.get("requestContext", {}).get("authorizer", {}).get("claims", {})
    return claims.get("sub")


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
            month_filter = params.get("month")      # e.g. 2026-12
            category_filter = params.get("category")
            tx_type_filter = params.get("type")     # expense or income
            search = (params.get("q") or "").lower()

            res = table.query(
                KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with("TX#")
            )
            items = res.get("Items", [])

            filtered = []
            for item in items:
                if month_filter and not item.get("date", "").startswith(month_filter):
                    continue
                if category_filter and item.get("category") != category_filter:
                    continue
                if tx_type_filter and item.get("tx_type") != tx_type_filter:
                    continue
                if search and search not in item.get("description", "").lower():
                    continue
                filtered.append(item)

            filtered.sort(key=lambda x: x.get("date", ""), reverse=True)
            return _response(200, {"items": filtered})

        body = json.loads(event.get("body") or "{}")

        if method == "POST":
            tx_id = str(uuid.uuid4())[:8]
            date_str = body.get("date") or datetime.now(timezone.utc).strftime("%Y-%m-%d")
            amount = Decimal(str(body.get("amount", 0)))
            item = {
                "PK": pk,
                "SK": f"TX#{date_str}#{tx_id}",
                "id": tx_id,
                "tx_type": body.get("tx_type", "expense"),
                "amount": amount,
                "category": body.get("category", "General"),
                "description": body.get("description", ""),
                "date": date_str,
                "receipt_key": body.get("receipt_key", ""),
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            table.put_item(Item=item)
            return _response(201, {"message": "Transaction created", "item": item})

        if method == "PUT":
            sk = body.get("SK")
            if not sk or not sk.startswith("TX#"):
                return _response(400, {"error": "Valid SK is required"})

            update_expr = "SET amount = :a, category = :c, description = :d, tx_type = :t"
            expr_vals = {
                ":a": Decimal(str(body.get("amount", 0))),
                ":c": body.get("category", "General"),
                ":d": body.get("description", ""),
                ":t": body.get("tx_type", "expense"),
            }
            res = table.update_item(
                Key={"PK": pk, "SK": sk},
                UpdateExpression=update_expr,
                ExpressionAttributeValues=expr_vals,
                ReturnValues="ALL_NEW",
            )
            return _response(200, {"message": "Transaction updated", "item": res.get("Attributes")})

        if method == "DELETE":
            params = event.get("queryStringParameters") or {}
            sk = params.get("sk") or body.get("SK")
            if not sk or not sk.startswith("TX#"):
                return _response(400, {"error": "Valid sk query parameter is required"})

            table.delete_item(Key={"PK": pk, "SK": sk})
            return _response(200, {"message": "Transaction deleted"})

        return _response(405, {"error": f"Method {method} not allowed"})

    except Exception as exc:
        print(f"Error in expenses handler: {exc}")
        return _response(500, {"error": "Internal server error"})