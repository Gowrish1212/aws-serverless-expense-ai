import json
import os
import sys
import boto3
import pytest
from moto import mock_aws

# Add backend/expenses to import path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../backend/expenses")))


@pytest.fixture
def expenses_module():
    with mock_aws():
        os.environ["AWS_DEFAULT_REGION"] = "ap-south-1"
        os.environ["TABLE_NAME"] = "expense-ai-test-table"

        dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
        dynamodb.create_table(
            TableName="expense-ai-test-table",
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )

        # Reload handler inside mock_aws so boto3 binds to the mocked table
        if "handler" in sys.modules:
            del sys.modules["handler"]
        import handler
        yield handler


def _event(method, user_id="user-123", body=None, query_params=None):
    return {
        "httpMethod": method,
        "requestContext": {
            "authorizer": {
                "claims": {"sub": user_id}
            }
        },
        "body": json.dumps(body) if body else None,
        "queryStringParameters": query_params,
    }


def test_unauthorized_request(expenses_module):
    res = expenses_module.lambda_handler({"httpMethod": "GET"}, None)
    assert res["statusCode"] == 401


def test_create_and_list_expense(expenses_module):
    create_res = expenses_module.lambda_handler(
        _event(
            "POST",
            body={
                "tx_type": "expense",
                "amount": 450,
                "category": "Food",
                "description": "Masala Dosa & Coffee",
                "date": "2026-12-17",
            },
        ),
        None,
    )
    assert create_res["statusCode"] == 201
    created_item = json.loads(create_res["body"])["item"]
    assert created_item["category"] == "Food"
    assert created_item["amount"] == 450.0

    list_res = expenses_module.lambda_handler(
        _event("GET", query_params={"month": "2026-12", "category": "Food"}),
        None,
    )
    assert list_res["statusCode"] == 200
    items = json.loads(list_res["body"])["items"]
    assert len(items) == 1
    assert items[0]["description"] == "Masala Dosa & Coffee"


def test_update_and_delete_expense(expenses_module):
    create_res = expenses_module.lambda_handler(
        _event(
            "POST",
            body={
                "tx_type": "expense",
                "amount": 200,
                "category": "Transport",
                "description": "Auto ride",
                "date": "2026-12-17",
            },
        ),
        None,
    )
    sk = json.loads(create_res["body"])["item"]["SK"]

    update_res = expenses_module.lambda_handler(
        _event(
            "PUT",
            body={
                "SK": sk,
                "tx_type": "expense",
                "amount": 250,
                "category": "Transport",
                "description": "Auto ride (return)",
            },
        ),
        None,
    )
    assert update_res["statusCode"] == 200
    assert json.loads(update_res["body"])["item"]["amount"] == 250.0

    delete_res = expenses_module.lambda_handler(
        _event("DELETE", query_params={"sk": sk}),
        None,
    )
    assert delete_res["statusCode"] == 200

    list_res = expenses_module.lambda_handler(_event("GET"), None)
    assert len(json.loads(list_res["body"])["items"]) == 0