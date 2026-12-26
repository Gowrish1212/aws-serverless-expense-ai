import json
import os
import urllib.error
import urllib.request
from collections import defaultdict
import boto3
from boto3.dynamodb.conditions import Key

TABLE_NAME = os.environ.get("TABLE_NAME", "expense-ai-dev-table")
AI_PROVIDER = os.environ.get("AI_PROVIDER", "bedrock").strip().lower()
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "apac.amazon.nova-micro-v1:0")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite").strip()

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(TABLE_NAME)
bedrock = boto3.client("bedrock-runtime")


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization",
            "Access-Control-Allow-Methods": "POST,OPTIONS",
        },
        "body": json.dumps(body),
    }


def _get_user_id(event):
    return event.get("requestContext", {}).get("authorizer", {}).get("claims", {}).get("sub")


def _build_monthly_summary(user_id, month):
    pk = f"USER#{user_id}"
    tx_res = table.query(
        KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with(f"TX#{month}")
    )
    budget_res = table.query(
        KeyConditionExpression=Key("PK").eq(pk) & Key("SK").begins_with(f"BUDGET#{month}#")
    )

    total_income = 0.0
    total_expense = 0.0
    by_category = defaultdict(float)

    for tx in tx_res.get("Items", []):
        amt = float(tx.get("amount", 0))
        if tx.get("tx_type") == "income":
            total_income += amt
        else:
            total_expense += amt
            by_category[tx.get("category", "General")] += amt

    budgets = {
        b.get("category", "General"): float(b.get("limit_amount", 0))
        for b in budget_res.get("Items", [])
    }

    return {
        "month": month,
        "total_income": round(total_income, 2),
        "total_expense": round(total_expense, 2),
        "net_savings": round(total_income - total_expense, 2),
        "spending_by_category": {k: round(v, 2) for k, v in by_category.items()},
        "monthly_budgets": budgets,
    }


def _ask_bedrock(prompt_text):
    payload = {
        "messages": [
            {"role": "user", "content": [{"text": prompt_text}]}
        ],
        "inferenceConfig": {
            "maxTokens": 450,
            "temperature": 0.4,
        },
    }
    response = bedrock.invoke_model(
        modelId=BEDROCK_MODEL_ID,
        body=json.dumps(payload),
        contentType="application/json",
        accept="application/json",
    )
    result = json.loads(response["body"].read())
    return result["output"]["message"]["content"][0]["text"]


def _ask_gemini(prompt_text):
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY environment variable is not set")

    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{GEMINI_MODEL}:generateContent"
    )
    payload = {
        "contents": [
            {"parts": [{"text": prompt_text}]}
        ],
        "generationConfig": {
            "temperature": 0.4,
            "maxOutputTokens": 450,
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": GEMINI_API_KEY,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            result = json.loads(resp.read().decode("utf-8"))
            return result["candidates"][0]["content"]["parts"][0]["text"]
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Gemini API error ({e.code}): {error_body}")


def _generate_insight(prompt_text):
    if AI_PROVIDER == "gemini":
        return _ask_gemini(prompt_text)
    return _ask_bedrock(prompt_text)


def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    user_id = _get_user_id(event)
    if not user_id:
        return _response(401, {"error": "Unauthorized"})

    try:
        body = json.loads(event.get("body") or "{}")
        month = body.get("month", "")
        question = body.get("question", "").strip()

        summary = _build_monthly_summary(user_id, month)

        if question:
            prompt = (
                "You are a helpful personal finance assistant. Answer the user's question "
                "concisely in INR (₹) using only the spending summary below.\n\n"
                f"Spending Summary:\n{json.dumps(summary, indent=2)}\n\n"
                f"User Question: {question}"
            )
        else:
            prompt = (
                "Analyze the following monthly personal finance summary (in INR ₹). "
                "Provide: 1) A short overview, 2) Top spending patterns, and "
                "3) 2-3 practical budget improvement tips.\n\n"
                f"Spending Summary:\n{json.dumps(summary, indent=2)}"
            )

        insight = _generate_insight(prompt)
        return _response(200, {"summary": summary, "insight": insight})

    except Exception as exc:
        print(f"Error in ai_insights handler: {exc}")
        return _response(500, {"error": "Could not generate AI insights"})