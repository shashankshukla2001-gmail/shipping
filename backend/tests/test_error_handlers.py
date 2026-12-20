"""Tests for the JSON error envelope handlers."""

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.errors import ApiError, register_error_handlers
from app.main import app as shipping_app

app = FastAPI()
register_error_handlers(app)

ERRORS = {
    "api": ApiError(409, "conflict_code", "Conflict message", {"id": 1}),
    "http": HTTPException(401, "Log in first", headers={"WWW-Authenticate": "Bearer"}),
    "structured": HTTPException(400, {"field": "name"}),
    "non-standard": HTTPException(499, "Client closed request"),
    "no-body": HTTPException(304),
    "unexpected": RuntimeError("secret cause"),
}


@app.get("/raise/{name}")
def raise_error(name: str):
    """Raise the named error."""
    raise ERRORS[name]


@app.get("/validate")
def validate(number: int):
    """Require an integer query parameter."""
    return number


# Return the 500 response instead of re-raising the exception in the test.
client = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("path", "status", "code", "message", "details"),
    [
        ("/raise/api", 409, "conflict_code", "Conflict message", {"id": 1}),
        ("/raise/http", 401, "unauthorized", "Log in first", None),
        ("/raise/structured", 400, "bad_request", "Bad Request", {"field": "name"}),
        ("/raise/non-standard", 499, "http_error", "Client closed request", None),
        ("/raise/unexpected", 500, "internal_server_error", "Internal server error", None),
        ("/unknown", 404, "not_found", "Not Found", None),
        (
            "/validate?number=abc",
            422,
            "validation_error",
            "Request validation failed",
            [
                {
                    "loc": ["query", "number"],
                    "msg": "Input should be a valid integer, unable to parse string as an integer",
                    "type": "int_parsing",
                }
            ],
        ),
    ],
)
def test_errors_use_the_envelope(path, status, code, message, details):
    """Every kind of error is returned in the same envelope."""
    response = client.get(path)

    assert response.status_code == status
    assert response.json() == {"error": {"code": code, "message": message, "details": details}}


def test_http_exception_headers_are_kept():
    """Headers set on an ``HTTPException`` reach the client."""
    assert client.get("/raise/http").headers["WWW-Authenticate"] == "Bearer"


def test_statuses_without_a_body_stay_empty():
    """Statuses that must not have a body get no envelope."""
    response = client.get("/raise/no-body")

    assert response.status_code == 304
    assert response.content == b""


def test_handlers_are_registered_on_the_shipping_app():
    """The real application returns the envelope too."""
    response = TestClient(shipping_app).get("/unknown")

    assert response.json()["error"]["code"] == "not_found"


@pytest.mark.parametrize(
    ("method", "path", "statuses"),
    [
        ("get", "/", {"500"}),
        ("post", "/boxes/required", {"422", "500", "503"}),
        ("post", "/boxes/", {"409", "422", "500"}),
        ("get", "/boxes/", {"500"}),
        ("get", "/boxes/{box_name}", {"404", "422", "500"}),
        ("delete", "/boxes/{box_name}", {"404", "422", "500"}),
    ],
)
def test_error_responses_are_documented(method, path, statuses):
    """The API docs list each route's errors with the envelope schema."""
    responses = shipping_app.openapi()["paths"][path][method]["responses"]
    errors = {status: body for status, body in responses.items() if status >= "400"}

    assert errors.keys() == statuses
    for body in errors.values():
        schema = body["content"]["application/json"]["schema"]
        assert schema == {"$ref": "#/components/schemas/ErrorEnvelope"}
