"""Exception handlers that return every error in one JSON envelope.

The envelope has the form::

    {"error": {"code": "box_not_found", "message": "box not found", "details": null}}
"""

from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.utils import is_body_allowed_for_status_code
from starlette.exceptions import HTTPException

from .api_error import ApiError
from .schemas import ErrorBody, ErrorEnvelope


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    """Build a JSON error envelope response.

    Args:
        status_code: HTTP status of the response.
        code: Machine-readable error identifier.
        message: Human-readable description.
        details: Optional extra information.
        headers: Optional response headers.

    Returns:
        JSONResponse: The response holding the envelope.
    """
    envelope = ErrorEnvelope(error=ErrorBody(code=code, message=message, details=details))
    return JSONResponse(status_code=status_code, content=jsonable_encoder(envelope), headers=headers)


async def handle_api_error(_request: Request, exc: ApiError) -> JSONResponse:
    """Return an ``ApiError`` as an envelope."""
    return error_response(exc.status_code, exc.code, exc.message, exc.details)


async def handle_http_exception(_request: Request, exc: HTTPException) -> Response:
    """Return a framework HTTP error (e.g. unknown route) as an envelope.

    The code is derived from the status, e.g. ``not_found`` for 404. A detail
    that is not a string is passed on as ``details``.
    """
    if not is_body_allowed_for_status_code(exc.status_code):
        return Response(status_code=exc.status_code, headers=exc.headers)
    try:
        status = HTTPStatus(exc.status_code)
        code, phrase = status.name.lower(), status.phrase
    except ValueError:  # Non-standard status code.
        code, phrase = "http_error", "HTTP error"
    if isinstance(exc.detail, str):
        return error_response(exc.status_code, code, exc.detail, headers=exc.headers)
    return error_response(exc.status_code, code, phrase, exc.detail, exc.headers)


async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Return request validation failures as an envelope.

    ``details`` lists the location, message and type of each failure. The
    rejected input is left out so it is not echoed back to the client.
    """
    details = [{key: error[key] for key in ("loc", "msg", "type")} for error in exc.errors()]
    return error_response(422, "validation_error", "Request validation failed", details)


async def handle_unexpected_error(_request: Request, _exc: Exception) -> JSONResponse:
    """Return a generic 500 envelope that doesn't expose the cause.

    Starlette re-raises the exception after responding, so the server still
    logs the traceback.
    """
    return error_response(500, "internal_server_error", "Internal server error")


def register_error_handlers(app: FastAPI) -> None:
    """Register the envelope handlers on the application.

    Args:
        app: The FastAPI application to configure.
    """
    app.add_exception_handler(ApiError, handle_api_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
