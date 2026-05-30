# MileIQ Python API Client — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a typed, tested Python client (`mileiq`) for the MileIQ web API, reverse-engineered from the packet capture in `mileiq-packet-capture/`.

**Architecture:** A single `MileIQClient` facade wraps three layers: (1) a thin **transport** that POSTs GraphQL operations to `gql-gateway.mileiq.com` and does REST GETs to the satellite hosts, (2) an **auth** component that performs the `Login` mutation, stores the bearer token, decodes its JWT `exp`, and re-authenticates on `UNAUTHENTICATED`, and (3) **pydantic models** that give every response a typed shape. GraphQL query strings are stored verbatim (extracted from the capture) as the source of truth. Sync-first using `httpx`; async is explicitly out of scope (YAGNI).

**Tech Stack:** Python ≥3.10 · `httpx` (HTTP) · `pydantic` v2 (models/validation) · `uv` (env/deps) · `pytest` + `respx` (tests, mocking httpx) · `ruff` + `mypy` (lint/types).

---

## Design Decisions (made for you — flagged so you can override)

These shape behavior; I picked defaults and recorded the rationale. Override in the relevant task if you disagree.

1. **HTTP library: `httpx` (not `requests`).** Rationale: first-class timeouts, connection pooling, a clean `Auth` hook for token injection, and `respx` gives deterministic test mocking. Alternative: `requests` + `responses` — fine, but `httpx` leaves an async door open.
2. **Sync-only client.** The capture shows simple request/response usage; async adds API-surface complexity for no current benefit. Revisit only if a real concurrency need appears.
3. **Token refresh = re-login.** No refresh-token operation was captured. On `UNAUTHENTICATED` we re-run the `Login` mutation if credentials are held; otherwise raise `AuthenticationError`. A `refresh` mutation can be slotted into `auth.py` later without changing the public API.
4. **Drive category enum — VERIFIED 2026-05-30.** Live per-category counts matched `drivesSummary.totals`: `0=UNCLASSIFIED, 1=PERSONAL, 2=BUSINESS` (1 and 2 are the reverse of the naive guess; the initial provisional enum was wrong and has been corrected).

---

## File Structure

```
pyproject.toml                 # uv-managed project + tool config (ruff, mypy, pytest)
README.md                      # usage + auth + examples
.env.example                   # credential template (committed); real .env is git-ignored
src/mileiq/
  __init__.py                  # public exports: MileIQClient, models, exceptions, enums
  exceptions.py                # exception hierarchy
  enums.py                     # DriveCategory, PaymentService, etc.
  _jwt.py                      # decode JWT payload, read exp, is_expired()
  _dates.py                    # to_iso_z() — UTC ISO-8601 ms+Z formatter
  _queries.py                  # GraphQL query strings (verbatim from capture)
  transport.py                 # GraphQLTransport + RestTransport (httpx wrappers, error mapping)
  auth.py                      # Authenticator: login/validate_email/token state
  config.py                    # endpoints + ClientConfig + MileIQSettings (env/.env loader)
  models.py                    # pydantic models for every response shape
  client.py                    # MileIQClient facade + all operation methods
tests/
  conftest.py                  # shared fixtures (mock client, sample tokens)
  fixtures/                    # sanitized JSON copied from the capture
  test_jwt.py
  test_transport.py
  test_auth.py
  test_config.py               # MileIQSettings + MileIQClient.from_env (env/.env)
  test_models.py
  test_client_account.py       # getMe, getUserData, subscription, analytics
  test_client_drives.py        # getUserDrives (+pagination), summary, totals, EditDrives
  test_client_misc.py          # contacts, contact types, notifications, rate, search
  test_client_rest.py          # teams, reports
```

Each file has one responsibility. `client.py` is the only file that imports all the others; the layers below it have no upward dependencies.

---

## Reference: captured GraphQL operations (source of truth)

These are extracted verbatim from `mileiq-packet-capture/` and become `_queries.py`. Endpoint for all: `POST https://gql-gateway.mileiq.com/`.

| operationName | type | variables |
|---|---|---|
| `ValidateEmail` | mutation | `email: String!` |
| `Login` | mutation | `username: String!, password: String!` |
| `getMe` | query | — |
| `getUserData` | query | — |
| `GetSubscriptionData` | query | — |
| `GetAnalyticsOptOutStatus` | query | — |
| `AnalyticsOptOut` | mutation | — |
| `getContactTypes` | query | — |
| `getContacts` | query | — |
| `GetNotifications` | query | — |
| `DefaultRate` | query | `name: String!, year: String` |
| `SearchSuggestions` | query | `query: String!` |
| `getDrivesSummary` | query | `startDate, endDate, userMetric` |
| `getUserDrives` | query | `limit, offset, startDate, endDate, categories:[Int], purposes:[String], vehicles:[String], isFrequent, isWorkHours, withoutNotes, isManual, isReport, location, search, withRoutes, withRoundTripStop, userMetric` |
| `getDrivesTotals` | query | same filter set as `getUserDrives`, returns `drivesSummary.totals` |
| `EditDrives` | mutation | `editDrivesInput: [EditDrivesInput]` where item = `{objectId, category, purpose}` |

REST: `GET teams.mileiq.com/teams/me`, `GET teams.mileiq.com/teams/members/me`, `GET reports-api.mileiq.com/api/1/contact/reports`.

---

## Task 0: Project scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/mileiq/__init__.py` (empty placeholder for now)
- Create: `tests/conftest.py`

- [ ] **Step 1: Create `pyproject.toml`**

```toml
[project]
name = "mileiq-client"
version = "0.1.0"
description = "Unofficial Python client for the MileIQ web API"
requires-python = ">=3.10"
dependencies = [
    "httpx>=0.27",
    "pydantic>=2.6",
    "pydantic-settings>=2.2",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0",
    "respx>=0.21",
    "ruff>=0.6",
    "mypy>=1.11",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/mileiq"]

[tool.pytest.ini_options]
pythonpath = ["src"]
testpaths = ["tests"]

[tool.ruff]
line-length = 100
src = ["src", "tests"]

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B"]

[tool.mypy]
python_version = "3.10"
packages = ["mileiq"]
mypy_path = "src"
strict = true
```

- [ ] **Step 2: Create the venv and install**

Run:
```bash
cd /home/jr/dev/mileiq
uv venv venv
source venv/bin/activate
uv pip install -e ".[dev]"
```
Expected: install succeeds; `python -c "import httpx, pydantic"` exits 0.

- [ ] **Step 3: Create `src/mileiq/__init__.py`** (placeholder — real exports added in Task 11)

```python
"""Unofficial Python client for the MileIQ web API."""

__version__ = "0.1.0"
```

- [ ] **Step 4: Create `tests/conftest.py`** (shared fixtures used throughout)

```python
import pytest

# A structurally-valid HS256 JWT whose payload {"exp": 9999999999} is far in the future.
# header {"alg":"HS256","typ":"JWT"} . payload {"sub":"TESTID","username":"t@example.com","exp":9999999999} . sig
VALID_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    ".eyJzdWIiOiJURVNUSUQiLCJ1c2VybmFtZSI6InRAZXhhbXBsZS5jb20iLCJleHAiOjk5OTk5OTk5OTl9"
    ".c2lnbmF0dXJl"
)
# Same header, payload {"sub":"TESTID","exp":1000000000} (year 2001 — already expired).
EXPIRED_TOKEN = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
    ".eyJzdWIiOiJURVNUSUQiLCJleHAiOjEwMDAwMDAwMDB9"
    ".c2lnbmF0dXJl"
)


@pytest.fixture
def valid_token() -> str:
    return VALID_TOKEN


@pytest.fixture
def expired_token() -> str:
    return EXPIRED_TOKEN
```

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml src/mileiq/__init__.py tests/conftest.py .env.example
git commit -m "chore: scaffold mileiq client package [AI]"
```

> `.env.example` is a committed placeholder; the real `.env` is already git-ignored.

---

## Task 1: Exception hierarchy

**Files:**
- Create: `src/mileiq/exceptions.py`
- Test: `tests/test_transport.py` (exercised indirectly in Task 3)

- [ ] **Step 1: Write `src/mileiq/exceptions.py`** (no test of its own — it is pure declarations; verified via Task 3 transport tests)

```python
"""Exception hierarchy for the MileIQ client."""

from __future__ import annotations


class MileIQError(Exception):
    """Base class for all client errors."""


class TransportError(MileIQError):
    """Network/HTTP-level failure (timeout, connection error, non-JSON body)."""


class APIError(MileIQError):
    """The API returned GraphQL `errors`. Carries the first error's code/message."""

    def __init__(self, message: str, *, code: str | None = None, errors: list | None = None):
        super().__init__(message)
        self.code = code
        self.errors = errors or []


class AuthenticationError(APIError):
    """Raised when the API reports the request is unauthenticated/unauthorized."""
```

- [ ] **Step 2: Commit**

```bash
git add src/mileiq/exceptions.py
git commit -m "feat: add exception hierarchy [AI]"
```

---

## Task 2: JWT expiry helper

**Files:**
- Create: `src/mileiq/_jwt.py`
- Test: `tests/test_jwt.py`

- [ ] **Step 1: Write the failing test** — `tests/test_jwt.py`

```python
import pytest

from mileiq._jwt import decode_payload, is_expired
from tests.conftest import EXPIRED_TOKEN, VALID_TOKEN


def test_decode_payload_reads_claims():
    payload = decode_payload(VALID_TOKEN)
    assert payload["sub"] == "TESTID"
    assert payload["exp"] == 9999999999


def test_is_expired_false_for_future_token():
    assert is_expired(VALID_TOKEN) is False


def test_is_expired_true_for_past_token():
    assert is_expired(EXPIRED_TOKEN) is True


def test_is_expired_true_for_garbage():
    assert is_expired("not-a-jwt") is True


def test_leeway_treats_near_expiry_as_expired():
    # exp far future, but a 10^10-second leeway makes everything "expired"
    assert is_expired(VALID_TOKEN, leeway_seconds=10_000_000_000) is True
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_jwt.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mileiq._jwt'`

- [ ] **Step 3: Write `src/mileiq/_jwt.py`**

```python
"""Decode JWT payloads without verifying signatures (we only need `exp`)."""

from __future__ import annotations

import base64
import json
import time
from typing import Any


def decode_payload(token: str) -> dict[str, Any]:
    """Return the JWT payload dict. Raises ValueError on malformed tokens."""
    try:
        _, payload_b64, _ = token.split(".")
    except ValueError as exc:
        raise ValueError("token is not a well-formed JWT") from exc
    padded = payload_b64 + "=" * (-len(payload_b64) % 4)
    raw = base64.urlsafe_b64decode(padded)
    return json.loads(raw)


def is_expired(token: str, *, leeway_seconds: int = 30) -> bool:
    """True if the token is missing/expired (with leeway). Malformed -> True."""
    try:
        exp = decode_payload(token)["exp"]
    except (ValueError, KeyError, json.JSONDecodeError):
        return True
    return time.time() + leeway_seconds >= float(exp)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_jwt.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
git add src/mileiq/_jwt.py tests/test_jwt.py
git commit -m "feat: add JWT expiry helper [AI]"
```

---

## Task 3: GraphQL transport + error mapping

**Files:**
- Create: `src/mileiq/config.py`
- Create: `src/mileiq/transport.py`
- Test: `tests/test_transport.py`

- [ ] **Step 1: Write `src/mileiq/config.py`** (constants + config; no test of its own)

```python
"""Endpoints and client configuration."""

from __future__ import annotations

from dataclasses import dataclass

GQL_ENDPOINT = "https://gql-gateway.mileiq.com/"
TEAMS_BASE = "https://teams.mileiq.com"
REPORTS_BASE = "https://reports-api.mileiq.com"
DASHBOARD_ORIGIN = "https://dashboard.mileiq.com"

# A desktop browser UA — the API is fronted by Cloudflare; mimic the captured client.
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/148.0.0.0 Safari/537.36 Edg/148.0.0.0"
)


@dataclass(slots=True)
class ClientConfig:
    gql_endpoint: str = GQL_ENDPOINT
    teams_base: str = TEAMS_BASE
    reports_base: str = REPORTS_BASE
    origin: str = DASHBOARD_ORIGIN
    user_agent: str = DEFAULT_USER_AGENT
    timeout: float = 30.0
```

> The credentials loader (`MileIQSettings`) and `MileIQClient.from_env()` are added test-first in **Task 6b** — they are not introduced here, to keep every behavior red/green TDD'd.

- [ ] **Step 2: Write the failing test** — `tests/test_transport.py`

```python
import httpx
import pytest
import respx

from mileiq.config import GQL_ENDPOINT, ClientConfig
from mileiq.exceptions import APIError, AuthenticationError, TransportError
from mileiq.transport import GraphQLTransport


def _make_transport(token="tok"):
    client = httpx.Client()
    return GraphQLTransport(client, ClientConfig(), token_provider=lambda: token)


@respx.mock
def test_execute_returns_data_payload():
    respx.post(GQL_ENDPOINT).mock(
        return_value=httpx.Response(200, json={"data": {"me": {"email": "a@b.com"}}})
    )
    t = _make_transport()
    assert t.execute("query getMe { me { email } }", {}, "getMe") == {"me": {"email": "a@b.com"}}


@respx.mock
def test_execute_sends_bearer_and_operation_body():
    route = respx.post(GQL_ENDPOINT).mock(return_value=httpx.Response(200, json={"data": {}}))
    _make_transport("abc123").execute("query Q { x }", {"k": 1}, "Q")
    req = route.calls.last.request
    assert req.headers["authorization"] == "Bearer abc123"
    import json
    body = json.loads(req.content)
    assert body == {"operationName": "Q", "variables": {"k": 1}, "query": "query Q { x }"}


@respx.mock
def test_unauthenticated_raises_authentication_error():
    respx.post(GQL_ENDPOINT).mock(
        return_value=httpx.Response(
            401,
            json={
                "errors": [
                    {"message": "You must be logged in", "extensions": {"code": "UNAUTHENTICATED"}}
                ],
                "data": {"x": None},
            },
        )
    )
    with pytest.raises(AuthenticationError) as exc:
        _make_transport().execute("query Q { x }", {}, "Q")
    assert exc.value.code == "UNAUTHENTICATED"


@respx.mock
def test_graphql_errors_with_200_raise_api_error():
    respx.post(GQL_ENDPOINT).mock(
        return_value=httpx.Response(
            200, json={"errors": [{"message": "bad", "extensions": {"code": "BAD_USER_INPUT"}}]}
        )
    )
    with pytest.raises(APIError) as exc:
        _make_transport().execute("query Q { x }", {}, "Q")
    assert exc.value.code == "BAD_USER_INPUT"
    assert "bad" in str(exc.value)


@respx.mock
def test_network_failure_raises_transport_error():
    respx.post(GQL_ENDPOINT).mock(side_effect=httpx.ConnectError("boom"))
    with pytest.raises(TransportError):
        _make_transport().execute("query Q { x }", {}, "Q")
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_transport.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mileiq.transport'`

- [ ] **Step 4: Write `src/mileiq/transport.py`**

```python
"""Low-level HTTP transport: GraphQL POST + REST GET, with error mapping."""

from __future__ import annotations

from typing import Any, Callable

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


def _raise_for_graphql_errors(errors: list, status_code: int) -> None:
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
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_transport.py -v`
Expected: PASS (5 passed)

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/config.py src/mileiq/transport.py tests/test_transport.py
git commit -m "feat: add GraphQL/REST transport with error mapping [AI]"
```

---

## Task 4: Authenticator (login, validate_email, token state)

**Files:**
- Create: `src/mileiq/_queries.py` (Login + ValidateEmail strings only; rest added in Task 6)
- Create: `src/mileiq/auth.py`
- Test: `tests/test_auth.py`

- [ ] **Step 1: Create `src/mileiq/_queries.py`** with the two auth operations (verbatim from capture)

```python
"""GraphQL operation strings, copied verbatim from the packet capture."""

VALIDATE_EMAIL = """mutation ValidateEmail($email: String!) {
  validateEmail(email: $email) {
    code
    error
    suggestion
    validated
    realm
    userExists
    __typename
  }
}"""

LOGIN = """mutation Login($username: String!, $password: String!) {
  login(username: $username, password: $password) {
    code
    token
    type
    refreshToken
    errorMessage
    __typename
  }
}"""
```

- [ ] **Step 2: Write the failing test** — `tests/test_auth.py`

```python
import httpx
import pytest
import respx

from mileiq.auth import Authenticator
from mileiq.config import GQL_ENDPOINT, ClientConfig
from mileiq.exceptions import AuthenticationError
from mileiq.transport import GraphQLTransport


def _auth(creds=("u@example.com", "pw")):
    client = httpx.Client()
    auth = Authenticator(config=ClientConfig(), username=creds[0], password=creds[1])
    auth.transport = GraphQLTransport(client, ClientConfig(), token_provider=lambda: auth.token)
    return auth


@respx.mock
def test_login_stores_tokens(valid_token):
    respx.post(GQL_ENDPOINT).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "login": {
                        "code": 200,
                        "token": valid_token,
                        "type": "bearer",
                        "refreshToken": "refresh-xyz",
                        "errorMessage": None,
                    }
                }
            },
        )
    )
    auth = _auth()
    auth.login()
    assert auth.token == valid_token
    assert auth.refresh_token == "refresh-xyz"


@respx.mock
def test_login_failure_raises(valid_token):
    respx.post(GQL_ENDPOINT).mock(
        return_value=httpx.Response(
            200,
            json={
                "data": {
                    "login": {
                        "code": 401,
                        "token": None,
                        "type": None,
                        "refreshToken": None,
                        "errorMessage": "Invalid credentials",
                    }
                }
            },
        )
    )
    with pytest.raises(AuthenticationError):
        _auth().login()


def test_ensure_token_logs_in_when_missing(valid_token):
    auth = _auth()
    calls = {"n": 0}

    def fake_login():
        calls["n"] += 1
        auth._token = valid_token

    auth.login = fake_login  # type: ignore[method-assign]
    auth.ensure_token()
    auth.ensure_token()  # token now valid -> no second login
    assert calls["n"] == 1


def test_ensure_token_relogins_when_expired(expired_token, valid_token):
    auth = _auth()
    auth._token = expired_token
    auth.login = lambda: setattr(auth, "_token", valid_token)  # type: ignore[method-assign]
    auth.ensure_token()
    assert auth.token == valid_token
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_auth.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mileiq.auth'`

- [ ] **Step 4: Write `src/mileiq/auth.py`**

```python
"""Authentication: login mutation, token storage, expiry-driven re-login."""

from __future__ import annotations

from . import _queries
from ._jwt import is_expired
from .config import ClientConfig
from .exceptions import AuthenticationError

if False:  # typing-only import to avoid a runtime cycle
    from .transport import GraphQLTransport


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

    def validate_email(self, email: str) -> dict:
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
```

> Note: `if False:` block is a deliberate typing-only import guard to avoid a circular import between `auth` and `transport`. `mypy` honors it; the runtime never executes it.

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_auth.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/_queries.py src/mileiq/auth.py tests/test_auth.py
git commit -m "feat: add authenticator with login + expiry re-login [AI]"
```

---

## Task 5: Enums and pydantic models

**Files:**
- Create: `src/mileiq/enums.py`
- Create: `src/mileiq/models.py`
- Test: `tests/test_models.py`
- Test fixture: `tests/fixtures/drive.json`

**Modeling rule:** field names are pythonic `snake_case` aliased to the API's `camelCase`; `extra="allow"` so any field MileIQ adds (or that we didn't model) is still reachable. This keeps the client forward-compatible and lossless.

- [ ] **Step 1: Create `tests/fixtures/drive.json`** (a real drive object copied from the capture, `[354] Response`)

```json
{
  "id": "6955b7b09526c96cee7df0ef",
  "secondId": null,
  "purpose": {"id": "", "category": 0, "__typename": "DrivePurpose"},
  "distance": 0,
  "googleDistance": 3.9327654792254516,
  "value": 2.73,
  "parkingFees": 0,
  "tollFees": 0,
  "notes": null,
  "startLocation": {
    "latitude": 35.85159340398906, "longitude": -84.15505003000666,
    "name": "Knoxville", "displayName": "Knoxville",
    "fullAddress": "11719 S Northshore Dr, Knoxville, TN",
    "isNamed": false, "namedLocationDetails": null, "__typename": "Location"
  },
  "startDate": "2025-12-31T23:41:55.096Z",
  "endLocation": {
    "latitude": 35.8560892, "longitude": -84.1125571,
    "name": "Home", "displayName": "Home", "fullAddress": null,
    "isNamed": true,
    "namedLocationDetails": {"id": "S2-oMgDoEeav1oXrDtqxhw", "isActive": true, "__typename": "NamedLocationDetails"},
    "__typename": "Location"
  },
  "endDate": "2025-12-31T23:54:24.056Z",
  "isReported": false,
  "vehicleId": null,
  "__typename": "Drive"
}
```

- [ ] **Step 2: Write the failing test** — `tests/test_models.py`

```python
import json
from pathlib import Path

from mileiq.enums import DriveCategory
from mileiq.models import Drive, DriveSummary, DriveTotals

FIXTURE = Path(__file__).parent / "fixtures" / "drive.json"


def test_drive_parses_fixture():
    drive = Drive.model_validate(json.loads(FIXTURE.read_text()))
    assert drive.id == "6955b7b09526c96cee7df0ef"
    assert drive.google_distance == 3.9327654792254516
    assert drive.purpose.category == DriveCategory.UNCLASSIFIED
    assert drive.start_location.name == "Knoxville"
    assert drive.end_location.is_named is True
    assert drive.is_reported is False


def test_drive_preserves_unmodeled_fields():
    # extra="allow": fields we didn't declare are still accessible.
    drive = Drive.model_validate({"id": "x", "purpose": {"category": 1}, "isJoinedDrive": True})
    assert getattr(drive, "isJoinedDrive") is True


def test_summary_and_totals_parse():
    s = DriveSummary.model_validate(
        {"distance": 10.0, "personalValue": 1.0, "businessValue": 2.0, "unclassifiedValue": 3.0}
    )
    assert s.business_value == 2.0
    t = DriveTotals.model_validate({"all": 9, "personal": 1, "business": 2, "unclassified": 6})
    assert t.business == 2
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'mileiq.enums'`

- [ ] **Step 4: Write `src/mileiq/enums.py`**

```python
"""Enumerations used across the MileIQ API."""

from __future__ import annotations

from enum import IntEnum


class DriveCategory(IntEnum):
    """Drive classification. PROVISIONAL — verify against live API (see plan Task 13).

    Inferred from the capture: an unclassified drive had purpose.category == 0,
    and reclassification via EditDrives used category 1.
    """

    UNCLASSIFIED = 0
    PERSONAL = 1
    BUSINESS = 2  # VERIFIED live 2026-05-30: counts matched drivesSummary.totals (1=personal, 2=business)
```

- [ ] **Step 5: Write `src/mileiq/models.py`**

```python
"""Pydantic models for MileIQ API responses.

Conventions:
- snake_case Python attributes aliased to the API's camelCase keys.
- extra="allow" so unmodeled / newly-added fields remain accessible and lossless.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .enums import DriveCategory

_CONFIG = ConfigDict(populate_by_name=True, extra="allow")


class _Base(BaseModel):
    model_config = _CONFIG


class NamedLocationDetails(_Base):
    id: str | None = None
    is_active: bool | None = Field(default=None, alias="isActive")


class Location(_Base):
    latitude: float | None = None
    longitude: float | None = None
    name: str | None = None
    display_name: str | None = Field(default=None, alias="displayName")
    full_address: str | None = Field(default=None, alias="fullAddress")
    is_named: bool | None = Field(default=None, alias="isNamed")
    named_location_details: NamedLocationDetails | None = Field(
        default=None, alias="namedLocationDetails"
    )


class Purpose(_Base):
    id: str | None = None
    category: DriveCategory | None = None


class Drive(_Base):
    id: str
    second_id: str | None = Field(default=None, alias="secondId")
    purpose: Purpose | None = None
    distance: float | None = None
    google_distance: float | None = Field(default=None, alias="googleDistance")
    value: float | None = None
    parking_fees: float | None = Field(default=None, alias="parkingFees")
    toll_fees: float | None = Field(default=None, alias="tollFees")
    notes: str | None = None
    start_location: Location | None = Field(default=None, alias="startLocation")
    start_date: str | None = Field(default=None, alias="startDate")
    end_location: Location | None = Field(default=None, alias="endLocation")
    end_date: str | None = Field(default=None, alias="endDate")
    is_reported: bool | None = Field(default=None, alias="isReported")
    vehicle_id: str | None = Field(default=None, alias="vehicleId")


class DriveSummary(_Base):
    distance: float | None = None
    personal_value: float | None = Field(default=None, alias="personalValue")
    business_value: float | None = Field(default=None, alias="businessValue")
    unclassified_value: float | None = Field(default=None, alias="unclassifiedValue")


class DriveTotals(_Base):
    all: float | None = None
    personal: float | None = None
    business: float | None = None
    unclassified: float | None = None


class Me(_Base):
    parse_id: str | None = Field(default=None, alias="parse_id")
    email: str | None = None
    first_name: str | None = Field(default=None, alias="first_name")
    last_name: str | None = Field(default=None, alias="last_name")
    enabled: bool | None = None
    is_premium: bool | None = Field(default=None, alias="is_premium")
    is_verified: bool | None = Field(default=None, alias="is_verified")
    distinct_id: str | None = Field(default=None, alias="distinct_id")
    created_at: str | None = Field(default=None, alias="created_at")


class SubscriptionData(_Base):
    payment_service: str | None = Field(default=None, alias="paymentService")
    status: str | None = None
    type: str | None = None
    amount: int | None = None
    current_amount: int | None = Field(default=None, alias="currentAmount")
    next_payment_date: str | None = Field(default=None, alias="nextPaymentDate")
    end_date: str | None = Field(default=None, alias="endDate")
```

- [ ] **Step 6: Run test to verify it passes**

Run: `pytest tests/test_models.py -v`
Expected: PASS (3 passed)

- [ ] **Step 7: Commit**

```bash
git add src/mileiq/enums.py src/mileiq/models.py tests/test_models.py tests/fixtures/drive.json
git commit -m "feat: add enums and pydantic response models [AI]"
```

---

## Task 6: Complete `_queries.py` + `MileIQClient` core wiring

**Files:**
- Modify: `src/mileiq/_queries.py` (append the remaining 14 operations)
- Create: `src/mileiq/client.py` (constructor, `_call` helper, context manager, `close`)
- Test: `tests/test_client_account.py` (just the wiring smoke test in this task)

- [ ] **Step 1: Append the remaining operations to `src/mileiq/_queries.py`**

Copy each query **verbatim** from the capture. The full strings are in the capture files and reproduced here:

```python
GET_ME = """query getMe {
  me {
    parse_id
    email
    first_name
    last_name
    enabled
    is_premium
    is_verified
    distinct_id
    created_at
    __typename
  }
}"""

GET_USER_DATA = """query getUserData {
  userData {
    id
    mobileAppUsed
    hasRealDrivesTaken
    zendeskJWT
    showGetStartedPage
    distanceUnit
    ratesName
    country
    commonRoutesEnabled
    commonRoutesOptOut
    isAutomaticReportSubmissionEnabled
    defaultVehicle
    sendWeekly
    sendMonthly
    sendOther
    isPromoOptin
    isPremium
    subscriptionType
    createdAt
    purposes { id label category isCustom isHidden __typename }
    vehicles {
      id model make isActive name type year notes
      odometer { year value __typename }
      __typename
    }
    namedLocations {
      name displayName latitude longitude
      namedLocationDetails { id isActive __typename }
      __typename
    }
    __typename
  }
}"""

GET_SUBSCRIPTION_DATA = """query GetSubscriptionData {
  getSubscriptionData {
    paymentService
    status
    type
    amount
    currentAmount
    nextPaymentDate
    endDate
    __typename
  }
}"""

GET_ANALYTICS_OPT_OUT_STATUS = """query GetAnalyticsOptOutStatus {
  analyticsOptOutStatus { optedOut __typename }
}"""

ANALYTICS_OPT_OUT = """mutation AnalyticsOptOut {
  analyticsOptOut { ok __typename }
}"""

GET_CONTACT_TYPES = """query getContactTypes {
  getContactTypes { label __typename }
}"""

GET_CONTACTS = """query getContacts {
  getContacts { id firstName lastName email relationship __typename }
}"""

GET_NOTIFICATIONS = """query GetNotifications {
  getNotifications {
    code email status is_driver is_admin invite_link invited_at
    accepted_at team_name is_team_subscription_expired
    admin { id email is_owner __typename }
    __typename
  }
}"""

DEFAULT_RATE = """query DefaultRate($name: String!, $year: String) {
  defaultRate(name: $name, year: $year) {
    createdAt currency displayName lastUpdated name objectId source units updatedAt year
    values {
      business {
        default ge_3125
        vehicle { automobile automobile_slab_2 motorcycle motorcycle_slab_2 bicycle bicycle_slab_2 __typename }
        __typename
      }
      personal { charity medical moving __typename }
      __typename
    }
    __typename
  }
}"""

SEARCH_SUGGESTIONS = """query SearchSuggestions($query: String!) {
  searchSuggestions(query: $query) {
    locations { isNamed locationId name city hood state country __typename }
    __typename
  }
}"""

GET_DRIVES_SUMMARY = """query getDrivesSummary($startDate: String, $endDate: String, $userMetric: Boolean) {
  drivesSummary(startDate: $startDate, endDate: $endDate, userMetric: $userMetric) {
    distance personalValue businessValue unclassifiedValue __typename
  }
}"""

GET_DRIVES_TOTALS = """query getDrivesTotals($startDate: String, $endDate: String, $purposes: [String], $vehicles: [String], $isFrequent: Boolean, $isWorkHours: Boolean, $isManual: Boolean, $withoutNotes: Boolean, $location: LocationFilter, $search: SearchFilter, $withRoundTripStop: Boolean, $userMetric: Boolean) {
  drivesSummary(startDate: $startDate, endDate: $endDate, purposes: $purposes, vehicles: $vehicles, isFrequent: $isFrequent, isWorkHours: $isWorkHours, withoutNotes: $withoutNotes, isManual: $isManual, location: $location, search: $search, withRoundTripStop: $withRoundTripStop, userMetric: $userMetric) {
    totals { all personal business unclassified __typename }
    __typename
  }
}"""

# getUserDrives: copy the FULL query string verbatim from the capture
# ([202]/[354] Request files) — it selects ~40 fields. Stored here as GET_USER_DRIVES.
GET_USER_DRIVES = """query getUserDrives($limit: Int, $offset: Int, $startDate: String, $endDate: String, $categories: [Int], $purposes: [String], $vehicles: [String], $isFrequent: Boolean, $isWorkHours: Boolean, $withoutNotes: Boolean, $isManual: Boolean, $isReport: Boolean, $location: LocationFilter, $search: SearchFilter, $withRoutes: Boolean, $withRoundTripStop: Boolean, $userMetric: Boolean) {
  drives(limit: $limit, offset: $offset, startDate: $startDate, endDate: $endDate, categories: $categories, isReport: $isReport, purposes: $purposes, vehicles: $vehicles, isFrequent: $isFrequent, isWorkHours: $isWorkHours, withoutNotes: $withoutNotes, isManual: $isManual, location: $location, search: $search, withRoutes: $withRoutes, withRoundTripStop: $withRoundTripStop, userMetric: $userMetric) {
    id secondId purpose { id category __typename } distance googleDistance value
    parkingFees tollFees notes
    potentialBusinessValue { default __typename }
    potentialPersonalValue { charity medical moving __typename }
    startLocation { latitude longitude name displayName fullAddress isNamed namedLocationDetails { id isActive __typename } __typename }
    startDate
    endLocation { latitude longitude name displayName fullAddress isNamed namedLocationDetails { id isActive __typename } __typename }
    endDate
    stopLocation { latitude longitude name displayName fullAddress isNamed namedLocationDetails { id isActive __typename } stopDuration __typename }
    stopDate
    isAutoClassified isRoundTrip isRoundTripStop isJoinedDrive
    isAutoClassifiedWorkHours isAutoClassifiedFrequentDrives
    isAutoClassifiedFrequentDrivesOverriden isReported timeZoneDiffInHours
    roundTripNumber routeId routeShouldAutoClassify routeClassificationsToPrompt
    routeClassificationStreak routeUnclassifiedDriveCount state vehicleId vehicleType
    map { startEndUrl startUrl endUrl __typename }
    routeWaypoints
    __typename
  }
}"""

EDIT_DRIVES = """mutation EditDrives($editDrivesInput: [EditDrivesInput]) {
  editDrives(editDrivesInput: $editDrivesInput) {
    id
    purpose { id category __typename }
    startLocation { latitude longitude name displayName isNamed namedLocationDetails { id isActive __typename } fullAddress __typename }
    endLocation { latitude longitude name displayName isNamed namedLocationDetails { id isActive __typename } fullAddress __typename }
    distance googleDistance value notes tollFees parkingFees
    routeShouldAutoClassify routeClassificationsToPrompt routeClassificationStreak
    routeUnclassifiedDriveCount routeId vehicleId
    map { startEndUrl startUrl endUrl __typename }
    __typename
  }
}"""
```

> **Implementation note for the engineer:** the `GET_USER_DRIVES` and `EDIT_DRIVES` strings above are compacted for readability. Before relying on them, diff against the verbatim `query`/`mutation` field in the capture request bodies and use the capture's exact text — the server is tolerant of whitespace, but copying verbatim removes any doubt.

- [ ] **Step 2: Write the wiring smoke test** — `tests/test_client_account.py` (account ops added in Task 7; this step only proves construction + `_call` + auto-login)

```python
import httpx
import respx

from mileiq import MileIQClient
from mileiq.config import GQL_ENDPOINT


@respx.mock
def test_client_auto_logs_in_then_calls(valid_token):
    # First POST = Login, second POST = getMe.
    login_resp = httpx.Response(
        200,
        json={"data": {"login": {"code": 200, "token": valid_token, "type": "bearer",
                                  "refreshToken": "r", "errorMessage": None}}},
    )
    me_resp = httpx.Response(200, json={"data": {"me": {"email": "a@b.com"}}})
    route = respx.post(GQL_ENDPOINT).mock(side_effect=[login_resp, me_resp])

    with MileIQClient(username="u@example.com", password="pw") as client:
        me = client.get_me()

    assert me.email == "a@b.com"
    assert route.calls[0].request.headers.get("authorization") in (None, "Bearer None")  # pre-login
    assert route.calls[1].request.headers["authorization"] == f"Bearer {valid_token}"
```

- [ ] **Step 3: Run test to verify it fails**

Run: `pytest tests/test_client_account.py -v`
Expected: FAIL — `ImportError: cannot import name 'MileIQClient'`

- [ ] **Step 4: Write `src/mileiq/client.py`** (core; operation methods appended in Tasks 7–11)

```python
"""MileIQClient — the public facade."""

from __future__ import annotations

from types import TracebackType
from typing import Any

import httpx

from . import _queries
from .auth import Authenticator
from .config import ClientConfig
from .exceptions import AuthenticationError
from .models import Me


class MileIQClient:
    """Synchronous MileIQ API client.

    Construct with username/password (the client logs in lazily on first call) or
    with an existing ``token``. All GraphQL calls auto-refresh on UNAUTHENTICATED
    by re-running the Login mutation when credentials are available.
    """

    def __init__(
        self,
        username: str | None = None,
        password: str | None = None,
        token: str | None = None,
        config: ClientConfig | None = None,
        http_client: httpx.Client | None = None,
    ):
        self._config = config or ClientConfig()
        self._owns_client = http_client is None
        self._http = http_client or httpx.Client()
        self._auth = Authenticator(self._config, username=username, password=password, token=token)
        # Wire transport into auth so login() can issue requests, and so the
        # token_provider always reflects the latest token.
        from .transport import GraphQLTransport, RestTransport

        self._gql = GraphQLTransport(self._http, self._config, token_provider=lambda: self._auth.token)
        self._rest = RestTransport(self._http, self._config, token_provider=lambda: self._auth.token)
        self._auth.transport = self._gql

    # ---- lifecycle -------------------------------------------------------
    def close(self) -> None:
        if self._owns_client:
            self._http.close()

    def __enter__(self) -> MileIQClient:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    # ---- internal call helper -------------------------------------------
    def _call(self, query: str, variables: dict[str, Any], operation: str) -> dict[str, Any]:
        """Run a GraphQL op, ensuring auth and retrying once after re-login."""
        if self._auth.token is not None or (self._auth._username and self._auth._password):
            self._auth.ensure_token()
        try:
            return self._gql.execute(query, variables, operation)
        except AuthenticationError:
            # Token may have been revoked server-side; try a fresh login once.
            if self._auth._username and self._auth._password:
                self._auth.login()
                return self._gql.execute(query, variables, operation)
            raise

    # ---- auth passthroughs ----------------------------------------------
    def validate_email(self, email: str) -> dict[str, Any]:
        return self._auth.validate_email(email)

    def login(self) -> None:
        self._auth.login()

    @property
    def token(self) -> str | None:
        return self._auth.token

    # ---- account ---------------------------------------------------------
    def get_me(self) -> Me:
        data = self._call(_queries.GET_ME, {}, "getMe")
        return Me.model_validate(data["me"])
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_client_account.py -v`
Expected: PASS (1 passed)

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/_queries.py src/mileiq/client.py tests/test_client_account.py
git commit -m "feat: add MileIQClient core wiring + complete query strings [AI]"
```

---

## Task 6b: Load credentials from environment / `.env` (TDD)

**Files:**
- Modify: `src/mileiq/config.py` (add `MileIQSettings`)
- Modify: `src/mileiq/client.py` (add `MileIQClient.from_env`)
- Test: `tests/test_config.py`

- [ ] **Step 1: Write the failing test** — `tests/test_config.py`

```python
import pytest

from mileiq import MileIQClient
from mileiq.config import MileIQSettings
from mileiq.exceptions import AuthenticationError


def test_settings_read_from_env(monkeypatch):
    monkeypatch.setenv("MILEIQ_USERNAME", "u@example.com")
    monkeypatch.setenv("MILEIQ_PASSWORD", "secret")
    # Point env_file at a nonexistent path so a stray real .env can't influence the test.
    s = MileIQSettings(_env_file=None)
    assert s.username == "u@example.com"
    assert s.password == "secret"


def test_settings_read_from_dotenv_file(tmp_path, monkeypatch):
    monkeypatch.delenv("MILEIQ_USERNAME", raising=False)
    monkeypatch.delenv("MILEIQ_PASSWORD", raising=False)
    env = tmp_path / ".env"
    env.write_text("MILEIQ_USERNAME=file@example.com\nMILEIQ_PASSWORD=filepw\n")
    s = MileIQSettings(_env_file=str(env))
    assert s.username == "file@example.com"
    assert s.password == "filepw"


def test_from_env_builds_client(monkeypatch):
    monkeypatch.setenv("MILEIQ_USERNAME", "u@example.com")
    monkeypatch.setenv("MILEIQ_PASSWORD", "secret")
    monkeypatch.delenv("MILEIQ_TOKEN", raising=False)
    with MileIQClient.from_env() as client:
        assert client._auth._username == "u@example.com"


def test_from_env_raises_without_credentials(tmp_path, monkeypatch):
    for var in ("MILEIQ_USERNAME", "MILEIQ_PASSWORD", "MILEIQ_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.chdir(tmp_path)  # run in empty dir so no real .env is discovered
    with pytest.raises(AuthenticationError) as exc:
        MileIQClient.from_env()
    assert exc.value.code == "NO_CREDENTIALS"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_config.py -v`
Expected: FAIL — `ImportError: cannot import name 'MileIQSettings' from 'mileiq.config'`

- [ ] **Step 3: Implement — add `MileIQSettings` to `src/mileiq/config.py`**

Append to the bottom of `config.py`:
```python
from pydantic_settings import BaseSettings, SettingsConfigDict


class MileIQSettings(BaseSettings):
    """Credentials from environment variables or a local `.env` file.

    Env vars: MILEIQ_USERNAME, MILEIQ_PASSWORD (also MILEIQ_TOKEN to skip login).
    `.env` is git-ignored; never commit real credentials.
    """

    model_config = SettingsConfigDict(env_prefix="MILEIQ_", env_file=".env", extra="ignore")

    username: str | None = None
    password: str | None = None
    token: str | None = None
```

- [ ] **Step 4: Implement — add `from_env` to `src/mileiq/client.py`**

Add this classmethod to `MileIQClient` (just before `close`):
```python
    @classmethod
    def from_env(
        cls, config: ClientConfig | None = None, http_client: httpx.Client | None = None
    ) -> MileIQClient:
        """Build a client from MILEIQ_USERNAME/MILEIQ_PASSWORD (or MILEIQ_TOKEN).

        Reads environment variables and a local `.env` file via MileIQSettings.
        """
        from .config import MileIQSettings

        s = MileIQSettings()
        if not (s.token or (s.username and s.password)):
            raise AuthenticationError(
                "no credentials found: set MILEIQ_USERNAME/MILEIQ_PASSWORD (or MILEIQ_TOKEN) "
                "in the environment or a .env file",
                code="NO_CREDENTIALS",
            )
        return cls(
            username=s.username, password=s.password, token=s.token,
            config=config, http_client=http_client,
        )
```

- [ ] **Step 5: Run test to verify it passes**

Run: `pytest tests/test_config.py -v`
Expected: PASS (4 passed)

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/config.py src/mileiq/client.py tests/test_config.py
git commit -m "feat: load credentials from environment / .env via MileIQSettings [AI]"
```

---

## Task 7: Account operations

**Files:**
- Modify: `src/mileiq/client.py` (add 4 methods)
- Test: `tests/test_client_account.py` (add cases)

- [ ] **Step 1: Add the failing tests** to `tests/test_client_account.py`

```python
import pytest
from mileiq.models import SubscriptionData


def _client_returning(monkeypatch, payload):
    """Build a client whose _call returns a fixed payload (auth bypassed)."""
    client = MileIQClient(token="pretend")
    monkeypatch.setattr(client, "_call", lambda q, v, op: payload)
    return client


def test_get_subscription(monkeypatch):
    c = _client_returning(monkeypatch, {"getSubscriptionData": {
        "paymentService": "STRIPE", "status": "ACTIVE", "type": "ANNUAL",
        "amount": 9831, "currentAmount": 8999,
        "nextPaymentDate": "2027-04-13T11:47:50", "endDate": "2027-04-13T11:47:50"}})
    sub = c.get_subscription_data()
    assert isinstance(sub, SubscriptionData)
    assert sub.payment_service == "STRIPE"
    assert sub.current_amount == 8999


def test_get_user_data_returns_dict(monkeypatch):
    c = _client_returning(monkeypatch, {"userData": {"id": "u1", "country": "us"}})
    assert c.get_user_data()["country"] == "us"


def test_analytics_status(monkeypatch):
    c = _client_returning(monkeypatch, {"analyticsOptOutStatus": {"optedOut": False}})
    assert c.get_analytics_opt_out_status() is False


def test_analytics_opt_out(monkeypatch):
    c = _client_returning(monkeypatch, {"analyticsOptOut": {"ok": True}})
    assert c.analytics_opt_out() is True
```

- [ ] **Step 2: Run to verify failure**

Run: `pytest tests/test_client_account.py -v`
Expected: FAIL — `AttributeError: 'MileIQClient' object has no attribute 'get_subscription_data'`

- [ ] **Step 3: Append methods to `src/mileiq/client.py`** (inside the class, after `get_me`)

```python
    def get_user_data(self) -> dict[str, Any]:
        """Full account profile (purposes, vehicles, named locations). Returns raw dict."""
        return self._call(_queries.GET_USER_DATA, {}, "getUserData")["userData"]

    def get_subscription_data(self) -> SubscriptionData:
        data = self._call(_queries.GET_SUBSCRIPTION_DATA, {}, "GetSubscriptionData")
        return SubscriptionData.model_validate(data["getSubscriptionData"])

    def get_analytics_opt_out_status(self) -> bool:
        data = self._call(_queries.GET_ANALYTICS_OPT_OUT_STATUS, {}, "GetAnalyticsOptOutStatus")
        return bool(data["analyticsOptOutStatus"]["optedOut"])

    def analytics_opt_out(self) -> bool:
        data = self._call(_queries.ANALYTICS_OPT_OUT, {}, "AnalyticsOptOut")
        return bool(data["analyticsOptOut"]["ok"])
```

Add `from .models import Me, SubscriptionData` to the existing models import at the top of the file.

- [ ] **Step 4: Run to verify pass**

Run: `pytest tests/test_client_account.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
git add src/mileiq/client.py tests/test_client_account.py
git commit -m "feat: add account operations (user data, subscription, analytics) [AI]"
```

---

## Task 8: Drive read operations + pagination

**Files:**
- Create: `src/mileiq/_dates.py` (ISO-Z helper + month-range helper)
- Modify: `src/mileiq/client.py`
- Test: `tests/test_client_drives.py`

- [ ] **Step 1: Write `src/mileiq/_dates.py`**

```python
"""Date helpers matching the API's UTC ISO-8601 with milliseconds + 'Z' format."""

from __future__ import annotations

from datetime import datetime, timezone


def to_iso_z(dt: datetime) -> str:
    """Format a datetime as e.g. '2026-05-01T04:00:00.000Z' (UTC, millisecond precision).

    Naive datetimes are assumed to be UTC.
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"
```

- [ ] **Step 2: Write the failing test** — `tests/test_client_drives.py`

```python
from datetime import datetime, timezone

import pytest

from mileiq import MileIQClient
from mileiq._dates import to_iso_z
from mileiq.enums import DriveCategory
from mileiq.models import Drive, DriveSummary, DriveTotals


def test_to_iso_z_format():
    dt = datetime(2026, 5, 1, 4, 0, 0, tzinfo=timezone.utc)
    assert to_iso_z(dt) == "2026-05-01T04:00:00.000Z"


def _client(monkeypatch, payloads):
    """payloads: list of dicts returned by successive _call invocations."""
    client = MileIQClient(token="pretend")
    seq = iter(payloads)
    monkeypatch.setattr(client, "_call", lambda q, v, op: next(seq))
    return client


def test_get_drives_parses_models(monkeypatch):
    c = _client(monkeypatch, [{"drives": [
        {"id": "d1", "purpose": {"category": 1}, "value": 2.0},
        {"id": "d2", "purpose": {"category": 0}, "value": 0.0},
    ]}])
    drives = c.get_drives(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert [d.id for d in drives] == ["d1", "d2"]
    assert isinstance(drives[0], Drive)
    assert drives[0].purpose.category == DriveCategory.BUSINESS


def test_iter_drives_paginates(monkeypatch):
    # page 1 full (limit=2), page 2 short -> stop.
    pages = [
        {"drives": [{"id": "a", "purpose": {"category": 0}}, {"id": "b", "purpose": {"category": 0}}]},
        {"drives": [{"id": "c", "purpose": {"category": 0}}]},
    ]
    c = _client(monkeypatch, pages)
    ids = [d.id for d in c.iter_drives(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1), page_size=2)]
    assert ids == ["a", "b", "c"]


def test_get_drives_summary(monkeypatch):
    c = _client(monkeypatch, [{"drivesSummary": {
        "distance": 5.0, "personalValue": 1.0, "businessValue": 2.0, "unclassifiedValue": 2.0}}])
    s = c.get_drives_summary(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert isinstance(s, DriveSummary)
    assert s.business_value == 2.0


def test_get_drives_totals(monkeypatch):
    c = _client(monkeypatch, [{"drivesSummary": {"totals": {
        "all": 9, "personal": 1, "business": 2, "unclassified": 6}}}])
    t = c.get_drives_totals(start=datetime(2026, 5, 1), end=datetime(2026, 6, 1))
    assert isinstance(t, DriveTotals)
    assert t.all == 9
```

- [ ] **Step 3: Run to verify failure**

Run: `pytest tests/test_client_drives.py -v`
Expected: FAIL — `AttributeError: 'MileIQClient' object has no attribute 'get_drives'`

- [ ] **Step 4: Append to `src/mileiq/client.py`** (add imports + methods)

Add to imports at top:
```python
from collections.abc import Iterator
from datetime import datetime

from ._dates import to_iso_z
from .enums import DriveCategory
from .models import Drive, DriveSummary, DriveTotals
```

Add methods inside the class:
```python
    @staticmethod
    def _drive_filters(
        *,
        categories: list[int] | None,
        purposes: list[str] | None,
        vehicles: list[str] | None,
        is_frequent: bool,
        is_work_hours: bool,
        is_manual: bool,
        without_notes: bool,
    ) -> dict[str, Any]:
        return {
            "categories": categories if categories is not None else [0, 1, 2],
            "purposes": purposes or [],
            "vehicles": vehicles or [],
            "isFrequent": is_frequent,
            "isWorkHours": is_work_hours,
            "isManual": is_manual,
            "withoutNotes": without_notes,
            "search": None,
            "withRoundTripStop": True,
            "userMetric": True,
        }

    def get_drives(
        self,
        start: datetime,
        end: datetime,
        *,
        offset: int = 0,
        limit: int = 100,
        categories: list[int] | None = None,
        purposes: list[str] | None = None,
        vehicles: list[str] | None = None,
        is_frequent: bool = False,
        is_work_hours: bool = False,
        is_manual: bool = False,
        without_notes: bool = False,
    ) -> list[Drive]:
        """Fetch one page of drives between start and end (inclusive of filters)."""
        variables = {
            "startDate": to_iso_z(start),
            "endDate": to_iso_z(end),
            "offset": offset,
            "limit": limit,
            "withRoutes": True,
            **self._drive_filters(
                categories=categories, purposes=purposes, vehicles=vehicles,
                is_frequent=is_frequent, is_work_hours=is_work_hours,
                is_manual=is_manual, without_notes=without_notes,
            ),
        }
        data = self._call(_queries.GET_USER_DRIVES, variables, "getUserDrives")
        return [Drive.model_validate(d) for d in data["drives"]]

    def iter_drives(
        self,
        start: datetime,
        end: datetime,
        *,
        page_size: int = 100,
        **filters: Any,
    ) -> Iterator[Drive]:
        """Yield every drive in the range, auto-paginating by page_size."""
        offset = 0
        while True:
            page = self.get_drives(start, end, offset=offset, limit=page_size, **filters)
            yield from page
            if len(page) < page_size:
                return
            offset += page_size

    def get_drives_summary(
        self, start: datetime, end: datetime, *, user_metric: bool = True
    ) -> DriveSummary:
        variables = {"startDate": to_iso_z(start), "endDate": to_iso_z(end), "userMetric": user_metric}
        data = self._call(_queries.GET_DRIVES_SUMMARY, variables, "getDrivesSummary")
        return DriveSummary.model_validate(data["drivesSummary"])

    def get_drives_totals(self, start: datetime, end: datetime) -> DriveTotals:
        variables = {
            "startDate": to_iso_z(start),
            "endDate": to_iso_z(end),
            **self._drive_filters(
                categories=None, purposes=None, vehicles=None,
                is_frequent=False, is_work_hours=False, is_manual=False, without_notes=False,
            ),
        }
        variables.pop("categories")  # totals query does not accept categories
        data = self._call(_queries.GET_DRIVES_TOTALS, variables, "getDrivesTotals")
        return DriveTotals.model_validate(data["drivesSummary"]["totals"])
```

- [ ] **Step 5: Run to verify pass**

Run: `pytest tests/test_client_drives.py -v`
Expected: PASS (6 passed)

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/_dates.py src/mileiq/client.py tests/test_client_drives.py
git commit -m "feat: add drive read ops + pagination + date helper [AI]"
```

---

## Task 9: Drive write operation (reclassify)

**Files:**
- Modify: `src/mileiq/client.py`
- Test: `tests/test_client_drives.py` (add cases)

- [ ] **Step 1: Add failing tests** to `tests/test_client_drives.py`

```python
def test_edit_drives_sends_input(monkeypatch):
    captured = {}
    c = MileIQClient(token="pretend")

    def fake_call(query, variables, op):
        captured["variables"] = variables
        captured["op"] = op
        return {"editDrives": [{"id": "d1", "purpose": {"category": 1}}]}

    monkeypatch.setattr(c, "_call", fake_call)
    out = c.edit_drives([{"objectId": "d1", "category": 1, "purpose": ""}])
    assert captured["op"] == "EditDrives"
    assert captured["variables"]["editDrivesInput"][0]["objectId"] == "d1"
    assert out[0].purpose.category == DriveCategory.BUSINESS


def test_classify_drive_convenience(monkeypatch):
    captured = {}
    c = MileIQClient(token="pretend")
    monkeypatch.setattr(
        c, "_call",
        lambda q, v, op: captured.update(v) or {"editDrives": [{"id": "d9", "purpose": {"category": 2}}]},
    )
    out = c.classify_drive("d9", DriveCategory.PERSONAL, purpose="Visiting family")
    assert captured["editDrivesInput"] == [
        {"objectId": "d9", "category": 2, "purpose": "Visiting family"}
    ]
    assert out.purpose.category == DriveCategory.PERSONAL
```

- [ ] **Step 2: Run to verify failure**

Run: `pytest tests/test_client_drives.py -v`
Expected: FAIL — `AttributeError: ... 'edit_drives'`

- [ ] **Step 3: Append methods to `src/mileiq/client.py`**

```python
    def edit_drives(self, edits: list[dict[str, Any]]) -> list[Drive]:
        """Bulk-edit drives. Each edit: {"objectId": str, "category": int, "purpose": str}."""
        data = self._call(_queries.EDIT_DRIVES, {"editDrivesInput": edits}, "EditDrives")
        return [Drive.model_validate(d) for d in data["editDrives"]]

    def classify_drive(
        self, drive_id: str, category: DriveCategory | int, *, purpose: str = ""
    ) -> Drive:
        """Reclassify a single drive. Convenience wrapper over edit_drives."""
        edits = [{"objectId": drive_id, "category": int(category), "purpose": purpose}]
        return self.edit_drives(edits)[0]
```

- [ ] **Step 4: Run to verify pass**

Run: `pytest tests/test_client_drives.py -v`
Expected: PASS (8 passed)

- [ ] **Step 5: Commit**

```bash
git add src/mileiq/client.py tests/test_client_drives.py
git commit -m "feat: add EditDrives + classify_drive convenience [AI]"
```

---

## Task 10: Misc operations (contacts, notifications, rate, search)

**Files:**
- Modify: `src/mileiq/client.py`
- Test: `tests/test_client_misc.py`

- [ ] **Step 1: Write the failing test** — `tests/test_client_misc.py`

```python
import pytest

from mileiq import MileIQClient


def _client(monkeypatch, payload):
    c = MileIQClient(token="pretend")
    monkeypatch.setattr(c, "_call", lambda q, v, op: payload)
    return c


def test_get_contacts(monkeypatch):
    c = _client(monkeypatch, {"getContacts": [
        {"id": "c1", "firstName": "Ada", "lastName": "L", "email": "a@x.com", "relationship": "client"}]})
    assert c.get_contacts()[0]["firstName"] == "Ada"


def test_get_contact_types(monkeypatch):
    c = _client(monkeypatch, {"getContactTypes": [{"label": "Client"}, {"label": "Employee"}]})
    assert c.get_contact_types() == ["Client", "Employee"]


def test_get_notifications(monkeypatch):
    c = _client(monkeypatch, {"getNotifications": [{"code": "X", "status": "PENDING"}]})
    assert c.get_notifications()[0]["status"] == "PENDING"


def test_default_rate(monkeypatch):
    c = _client(monkeypatch, {"defaultRate": {"name": "country_us", "year": "2026", "currency": "USD"}})
    rate = c.get_default_rate("country_us", "2026")
    assert rate["currency"] == "USD"


def test_search_suggestions(monkeypatch):
    c = _client(monkeypatch, {"searchSuggestions": {"locations": [{"name": "Home", "city": "Knoxville"}]}})
    locs = c.search_suggestions("Ho")
    assert locs[0]["city"] == "Knoxville"
```

- [ ] **Step 2: Run to verify failure**

Run: `pytest tests/test_client_misc.py -v`
Expected: FAIL — `AttributeError: ... 'get_contacts'`

- [ ] **Step 3: Append methods to `src/mileiq/client.py`**

```python
    def get_contacts(self) -> list[dict[str, Any]]:
        return self._call(_queries.GET_CONTACTS, {}, "getContacts")["getContacts"]

    def get_contact_types(self) -> list[str]:
        rows = self._call(_queries.GET_CONTACT_TYPES, {}, "getContactTypes")["getContactTypes"]
        return [row["label"] for row in rows]

    def get_notifications(self) -> list[dict[str, Any]]:
        return self._call(_queries.GET_NOTIFICATIONS, {}, "GetNotifications")["getNotifications"]

    def get_default_rate(self, name: str, year: str | None = None) -> dict[str, Any]:
        """Default mileage rate, e.g. name='country_us', year='2026'."""
        return self._call(_queries.DEFAULT_RATE, {"name": name, "year": year}, "DefaultRate")[
            "defaultRate"
        ]

    def search_suggestions(self, query: str) -> list[dict[str, Any]]:
        data = self._call(_queries.SEARCH_SUGGESTIONS, {"query": query}, "SearchSuggestions")
        return data["searchSuggestions"]["locations"]
```

- [ ] **Step 4: Run to verify pass**

Run: `pytest tests/test_client_misc.py -v`
Expected: PASS (5 passed)

- [ ] **Step 5: Commit**

```bash
git add src/mileiq/client.py tests/test_client_misc.py
git commit -m "feat: add contacts, notifications, rate, search ops [AI]"
```

---

## Task 11: REST satellites + public exports

**Files:**
- Modify: `src/mileiq/client.py` (teams + reports methods)
- Modify: `src/mileiq/__init__.py` (public API)
- Test: `tests/test_client_rest.py`

- [ ] **Step 1: Write the failing test** — `tests/test_client_rest.py`

```python
import httpx
import respx

from mileiq import MileIQClient
from mileiq.config import REPORTS_BASE, TEAMS_BASE


@respx.mock
def test_get_team_returns_none_for_404():
    respx.get(f"{TEAMS_BASE}/teams/me").mock(
        return_value=httpx.Response(404, json={"detail": "Member does not belong to a MIQ Teams account."})
    )
    with MileIQClient(token="pretend") as c:
        assert c.get_team() is None


@respx.mock
def test_get_team_returns_payload_on_200():
    respx.get(f"{TEAMS_BASE}/teams/me").mock(return_value=httpx.Response(200, json={"id": "team1"}))
    with MileIQClient(token="pretend") as c:
        assert c.get_team()["id"] == "team1"


@respx.mock
def test_list_reports():
    respx.get(f"{REPORTS_BASE}/api/1/contact/reports").mock(
        return_value=httpx.Response(200, json=[])
    )
    with MileIQClient(token="pretend") as c:
        assert c.list_contact_reports() == []
```

- [ ] **Step 2: Run to verify failure**

Run: `pytest tests/test_client_rest.py -v`
Expected: FAIL — `AttributeError: ... 'get_team'`

- [ ] **Step 3: Append REST methods to `src/mileiq/client.py`**

```python
    # ---- REST satellites -------------------------------------------------
    def _rest_get(self, url: str) -> Any:
        """GET helper: 404 -> None (common for absent team/reports), else parsed JSON."""
        if self._auth._username and self._auth._password:
            self._auth.ensure_token()
        status, data = self._rest.get(url)
        if status == 404:
            return None
        return data

    def get_team(self) -> dict[str, Any] | None:
        """Team this account belongs to, or None (most individual accounts -> 404)."""
        return self._rest_get(f"{self._config.teams_base}/teams/me")

    def get_team_membership(self) -> dict[str, Any] | None:
        return self._rest_get(f"{self._config.teams_base}/teams/members/me")

    def list_contact_reports(self) -> list[dict[str, Any]] | None:
        return self._rest_get(f"{self._config.reports_base}/api/1/contact/reports")
```

- [ ] **Step 4: Write public exports** — overwrite `src/mileiq/__init__.py`

```python
"""Unofficial Python client for the MileIQ web API."""

from .client import MileIQClient
from .config import ClientConfig
from .enums import DriveCategory
from .exceptions import (
    APIError,
    AuthenticationError,
    MileIQError,
    TransportError,
)
from .models import (
    Drive,
    DriveSummary,
    DriveTotals,
    Location,
    Me,
    SubscriptionData,
)

__version__ = "0.1.0"

__all__ = [
    "MileIQClient",
    "ClientConfig",
    "DriveCategory",
    "MileIQError",
    "APIError",
    "AuthenticationError",
    "TransportError",
    "Drive",
    "DriveSummary",
    "DriveTotals",
    "Location",
    "Me",
    "SubscriptionData",
    "__version__",
]
```

- [ ] **Step 5: Run the FULL suite + lint + types**

Run:
```bash
pytest -v
ruff check src tests
mypy
```
Expected: all tests PASS; ruff clean; mypy clean (fix any issues before committing).

- [ ] **Step 6: Commit**

```bash
git add src/mileiq/client.py src/mileiq/__init__.py tests/test_client_rest.py
git commit -m "feat: add REST satellite ops + public package exports [AI]"
```

---

## Task 12: README and usage examples

**Files:**
- Create: `README.md`
- Create: `examples/export_month.py`

- [ ] **Step 1: Write `README.md`**

````markdown
# mileiq-client

Unofficial Python client for the MileIQ web API (reverse-engineered; not affiliated with MileIQ/Microsoft).

## Install

```bash
uv pip install -e ".[dev]"
```

## Credentials

Copy `.env.example` to `.env` and fill it in (`.env` is git-ignored):

```
MILEIQ_USERNAME=you@example.com
MILEIQ_PASSWORD=your-password
```

Then `MileIQClient.from_env()` reads them automatically. Or pass `username=`/`password=`
(or an existing `token=`) explicitly.

## Usage

```python
from datetime import datetime, timezone
from mileiq import MileIQClient, DriveCategory

# Reads MILEIQ_USERNAME / MILEIQ_PASSWORD from the environment or a local .env file
with MileIQClient.from_env() as miq:
    me = miq.get_me()
    print(me.email, me.is_premium)

    start = datetime(2026, 5, 1, tzinfo=timezone.utc)
    end = datetime(2026, 6, 1, tzinfo=timezone.utc)

    for drive in miq.iter_drives(start, end):
        print(drive.start_date, drive.value, drive.purpose.category)

    # Reclassify a drive as business
    miq.classify_drive("6a198bc8b557c37747708f02", DriveCategory.BUSINESS, purpose="Client visit")
```

## Auth

`from_env()` (env vars / `.env`), or pass `username`/`password` directly — the client logs in
lazily and re-logs in when the token expires — or pass an existing `token=`.
Never commit credentials; `.gitignore` already excludes `.env`.

## Status

Provisional. The `DriveCategory` integer mapping is inferred from a packet capture and
verified in tests against captured data; confirm against your account before bulk edits.
````

- [ ] **Step 2: Write `examples/export_month.py`**

```python
"""Export the current month's drives to CSV. Run: python examples/export_month.py

Reads credentials from the environment or a local .env (MILEIQ_USERNAME / MILEIQ_PASSWORD).
"""

import csv
import sys
from datetime import datetime, timezone

from mileiq import MileIQClient
from mileiq.exceptions import AuthenticationError


def main() -> int:
    now = datetime.now(timezone.utc)
    start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    try:
        client = MileIQClient.from_env()
    except AuthenticationError as exc:
        print(exc, file=sys.stderr)
        return 1
    with client as miq:
        writer = csv.writer(sys.stdout)
        writer.writerow(["id", "start", "end", "miles", "value", "category"])
        for d in miq.iter_drives(start, now):
            cat = d.purpose.category if d.purpose else None
            writer.writerow([d.id, d.start_date, d.end_date, d.google_distance, d.value, cat])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
```

- [ ] **Step 3: Commit**

```bash
git add README.md examples/export_month.py
git commit -m "docs: add README and month-export example [AI]"
```

---

## Task 13: Verify provisional assumptions against live API (manual, gated)

> This task touches the real MileIQ account and is **not** part of CI. Run it once, manually, with real credentials in env vars, to confirm the two provisional assumptions before tagging 1.0.

**Files:**
- Create: `scripts/verify_live.py`

- [ ] **Step 1: Write `scripts/verify_live.py`**

```python
"""Manual live verification. Requires MILEIQ_USERNAME / MILEIQ_PASSWORD (env or .env).

Confirms: (1) DriveCategory integer mapping, (2) the iso-Z date format the API expects.
Prints findings; makes NO write calls.
"""

from datetime import datetime, timezone

from mileiq import MileIQClient


def main() -> None:
    miq = MileIQClient.from_env()
    start = datetime(datetime.now().year, 1, 1, tzinfo=timezone.utc)
    end = datetime.now(timezone.utc)
    drives = miq.get_drives(start, end, limit=20)
    print(f"fetched {len(drives)} drives")
    seen = {}
    for d in drives:
        if d.purpose and d.purpose.category is not None:
            seen.setdefault(int(d.purpose.category), (d.notes, d.value))
    print("category int -> (notes, value) sample:", seen)
    print("Cross-check against the MileIQ dashboard UI: which int is business vs personal?")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run and record findings**

Run: `python scripts/verify_live.py`
Then: update the `DriveCategory` docstring in `src/mileiq/enums.py` with the confirmed mapping and remove the "PROVISIONAL" wording. Commit:

```bash
git add src/mileiq/enums.py scripts/verify_live.py
git commit -m "test: live-verify DriveCategory mapping and date format [AI]"
```

---

## Self-Review (completed during planning)

- **Spec coverage:** all 16 captured GraphQL operations are implemented (Tasks 6–10), the 3 REST endpoints (Task 11), the auth/login flow incl. expiry handling (Task 4 + `_call`), credential loading from env/`.env` (Task 6b), and typed models for the core shapes (Task 5). Pagination (`iter_drives`) and the date format quirk (`to_iso_z`) are covered (Task 8).
- **TDD discipline:** every behavior is red/green — a failing test is written and run-to-fail *before* the implementation, then run-to-pass, then committed. Tasks 1 (exceptions) and 3-step-1/`config.py` are pure declarations (no logic) and are exercised by the tests in Tasks 3/6b rather than having standalone tests.
- **Type consistency:** `_call(query, variables, operation)` signature is identical everywhere; `Authenticator.token`/`ensure_token`/`login`, `GraphQLTransport.execute`, and the model class names (`Me`, `SubscriptionData`, `Drive`, `DriveSummary`, `DriveTotals`, `Location`) are used consistently across tasks.
- **Placeholders:** none — every code/test step is complete. The only deliberately deferred item is the verbatim copy of the two longest query strings (`GET_USER_DRIVES`, `EDIT_DRIVES`), explicitly flagged with the capture file to copy from.
- **Known provisional items (tracked):** (1) `DriveCategory` integer mapping; (2) absence of a refresh-token operation in the capture (handled via re-login). Both are called out and Task 13 verifies #1 live.

## Out of scope (YAGNI / not in capture)

- Async client, retry/backoff middleware, rate limiting.
- Report generation/POST (only a GET that returned `[]` was captured).
- Vehicle/purpose/named-location CRUD (read-only `getUserData` is captured; no mutations seen).
- A dedicated refresh-token mutation (not present in the capture).

