"""Exception hierarchy for the MileIQ client."""

from __future__ import annotations

from typing import Any


class MileIQError(Exception):
    """Base class for all client errors."""


class TransportError(MileIQError):
    """Network/HTTP-level failure (timeout, connection error, non-JSON body)."""


class APIError(MileIQError):
    """The API returned GraphQL `errors`. Carries the first error's code/message."""

    def __init__(self, message: str, *, code: str | None = None, errors: list[Any] | None = None):
        super().__init__(message)
        self.code = code
        self.errors = errors or []


class AuthenticationError(APIError):
    """Raised when the API reports the request is unauthenticated/unauthorized."""
