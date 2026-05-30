import httpx
import respx

from mileiq import MileIQClient
from mileiq.config import GQL_ENDPOINT
from mileiq.models import SubscriptionData


def _client_returning(monkeypatch, payload):
    """Build a client whose _call returns a fixed payload (auth bypassed)."""
    client = MileIQClient(token="pretend")
    monkeypatch.setattr(client, "_call", lambda q, v, op: payload)
    return client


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
