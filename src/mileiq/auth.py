"""Authentication: login mutation, token storage, expiry-driven re-login."""

from __future__ import annotations

from typing import Any

from . import _queries
from ._jwt import is_expired
from .config import ClientConfig
from .exceptions import AuthenticationError

if False:  # typing-only import to avoid a runtime cycle
    from .transport import GraphQLTransport


# AIDEV-NOTE: Authenticator holds creds + bearer token; refreshes via re-login on expiry.
# transport is wired post-construction by MileIQClient (transport needs token_provider=this).
class Authenticator:
    """Holds credentials + the current bearer token; refreshes by re-login."""

    def __init__(
        self,
        config: ClientConfig,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
    ):
        self._config = config
        self._username = username
        self._password = password
        self._token: str | None = token
        self._refresh_token: str | None = None
        # Wired by MileIQClient after construction (transport needs token_provider=this).
        self.transport: GraphQLTransport | None = None

    @property
    def token(self) -> str | None:
        return self._token

    @property
    def refresh_token(self) -> str | None:
        return self._refresh_token

    def validate_email(self, email: str) -> dict[str, Any]:
        assert self.transport is not None
        data = self.transport.execute(_queries.VALIDATE_EMAIL, {"email": email}, "ValidateEmail")
        return data["validateEmail"]

    def login(self) -> None:
        if not self._username or not self._password:
            raise AuthenticationError("no credentials available to log in", code="NO_CREDENTIALS")
        assert self.transport is not None
        data = self.transport.execute(
            _queries.LOGIN,
            {"username": self._username, "password": self._password},
            "Login",
        )
        result = data["login"]
        if not result.get("token"):
            raise AuthenticationError(
                result.get("errorMessage") or "login failed",
                code=str(result.get("code")),
            )
        self._token = result["token"]
        self._refresh_token = result.get("refreshToken")

    def ensure_token(self) -> None:
        """Guarantee a non-expired token, logging in if necessary."""
        if self._token is None or is_expired(self._token):
            self.login()
