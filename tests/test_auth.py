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
