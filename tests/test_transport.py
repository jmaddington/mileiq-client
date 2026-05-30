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
