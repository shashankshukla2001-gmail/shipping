"""Schemas that define and document the JSON error envelope."""

from typing import Any

from pydantic import BaseModel


class ErrorBody(BaseModel):
    """What went wrong.

    Attributes:
        code: Machine-readable identifier clients can branch on.
        message: Human-readable description.
        details: Optional extra information.
    """

    code: str
    message: str
    details: Any = None


class ErrorEnvelope(BaseModel):
    """Body of every error response.

    Attributes:
        error: The error being reported.
    """

    error: ErrorBody


def error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    """Document error statuses for the ``responses`` argument of a route or app.

    Args:
        status_codes: The error statuses that can be returned.

    Returns:
        dict: The envelope schema for each status.
    """
    return {status_code: {"model": ErrorEnvelope} for status_code in status_codes}
