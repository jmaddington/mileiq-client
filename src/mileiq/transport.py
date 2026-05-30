"""Low-level HTTP transport: GraphQL POST + REST GET, with error mapping."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import httpx

from .config import ClientConfig
from .exceptions import APIError, AuthenticationError, TransportError

TokenProvider = Callable[[], str | None]


class GraphQLTransport:
    """POSTs a single GraphQL operation and unwraps `data` / raises on `errors`."""

    def __init__(self, client: httpx.Client, config: ClientConfig, token_provider: TokenProvider):
        self._client = client
        self._config = config
        self._token_provider = token_provider

    def _headers(self) -> dict[str, str]:
        headers = {
            "content-type": "application/json",
            "accept": "*/*",
            "origin": self._config.origin,
            "referer": self._config.origin + "/",
            "user-agent": self._config.user_agent,
        }
        token = self._token_provider()
        if token:
            headers["authorization"] = f"Bearer {token}"
        return headers

    def execute(self, query: str, variables: dict[str, Any], operation_name: str) -> dict[str, Any]:
        payload = {"operationName": operation_name, "variables": variables, "query": query}
        try:
            resp = self._client.post(
                self._config.gql_endpoint,
                json=payload,
                headers=self._headers(),
                timeout=self._config.timeout,
            )
        except httpx.HTTPError as exc:
            raise TransportError(f"request to GraphQL gateway failed: {exc}") from exc

        try:
            body = resp.json()
        except ValueError as exc:
            raise TransportError(
                f"non-JSON response (status {resp.status_code})"
            ) from exc

        errors = body.get("errors")
        if errors:
            _raise_for_graphql_errors(errors, resp.status_code)
        if resp.status_code >= 400:
            raise TransportError(f"HTTP {resp.status_code} from GraphQL gateway")
        return body.get("data") or {}


# AIDEV-NOTE: error-mapping; GraphQL returns 200 with an `errors` array even on failure,
# so we map on the first error's extensions.code; 401 or UNAUTHENTICATED -> AuthenticationError.
def _raise_for_graphql_errors(errors: list[Any], status_code: int) -> None:
    first = errors[0] if errors else {}
    code = (first.get("extensions") or {}).get("code")
    message = first.get("message", "GraphQL error")
    if code == "UNAUTHENTICATED" or status_code == 401:
        raise AuthenticationError(message, code=code or "UNAUTHENTICATED", errors=errors)
    raise APIError(message, code=code, errors=errors)


class RestTransport:
    """Plain authenticated GET for the satellite REST hosts."""

    def __init__(self, client: httpx.Client, config: ClientConfig, token_provider: TokenProvider):
        self._client = client
        self._config = config
        self._token_provider = token_provider

    def get(self, url: str) -> tuple[int, Any]:
        """Return (status_code, parsed_json_or_none). Maps network errors only."""
        headers = {
            "accept": "*/*",
            "origin": self._config.origin,
            "referer": self._config.origin + "/",
            "user-agent": self._config.user_agent,
        }
        token = self._token_provider()
        if token:
            headers["authorization"] = f"Bearer {token}"
        try:
            resp = self._client.get(url, headers=headers, timeout=self._config.timeout)
        except httpx.HTTPError as exc:
            raise TransportError(f"GET {url} failed: {exc}") from exc
        try:
            data = resp.json()
        except ValueError:
            data = None
        return resp.status_code, data
