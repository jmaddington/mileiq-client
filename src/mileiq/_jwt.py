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
