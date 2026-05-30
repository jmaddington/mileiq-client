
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
