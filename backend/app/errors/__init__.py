"""Shared error handling package (``ApiError`` and the JSON error envelope)."""

from .api_error import ApiError
from .handlers import register_error_handlers
from .schemas import ErrorEnvelope, error_responses

__all__ = ["ApiError", "ErrorEnvelope", "error_responses", "register_error_handlers"]
