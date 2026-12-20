"""Application error that is returned to clients as a JSON error envelope."""

from typing import Any


class ApiError(Exception):
    """An error with an HTTP status and a stable, machine-readable code.

    Attributes:
        status_code: HTTP status of the response.
        code: Identifier clients can branch on (e.g. ``box_not_found``).
        message: Human-readable description.
        details: Optional JSON-serializable extra information.
    """

    def __init__(self, status_code: int, code: str, message: str, details: Any = None) -> None:
        """Initialize the error.

        Args:
            status_code: HTTP status of the response.
            code: Identifier clients can branch on.
            message: Human-readable description.
            details: Optional JSON-serializable extra information.
        """
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details
