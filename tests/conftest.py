import pytest

# A structurally-valid HS256 JWT whose payload {"exp": 9999999999} is far in the future.
# header {"alg":"HS256","typ":"JWT"} .
# payload {"sub":"TESTID","username":"t@example.com","exp":9999999999} . sig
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
