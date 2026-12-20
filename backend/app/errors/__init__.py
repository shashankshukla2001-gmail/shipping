"""Shared error handling package (``ApiError`` and the JSON error envelope)."""

from .api_error import ApiError
from .handlers import register_error_handlers

__all__ = ["ApiError", "register_error_handlers"]
