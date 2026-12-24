import base64
import hashlib
import hmac
import json
import time

import pytest

from tokens import create_token, verify_token

SECRET = "test-secret"


def _signed_token(payload, secret=SECRET):
    """Firma un payload arbitrario para probar validaciones de verify_token."""
    body = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    payload_b64 = base64.urlsafe_b64encode(body).rstrip(b"=").decode("ascii")
    digest = hmac.new(
        secret.encode("utf-8"), payload_b64.encode("ascii"), hashlib.sha256
    ).digest()
    signature = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return f"{payload_b64}.{signature}"


def test_create_and_verify_token_roundtrip():
    token = create_token("jane.doe", SECRET)

    assert verify_token(token, SECRET) == "jane.doe"


def test_create_token_sets_sub_and_exp():
    token = create_token("jane.doe", SECRET, ttl_seconds=60)
    payload_b64 = token.split(".")[0]
    padding = "=" * (-len(payload_b64) % 4)
    payload = json.loads(base64.urlsafe_b64decode(payload_b64 + padding))

    assert payload["sub"] == "jane.doe"
    assert 0 < payload["exp"] - time.time() <= 61


def test_verify_token_rejects_tampered_signature():
    token = create_token("jane.doe", SECRET)
    payload_b64, signature = token.split(".")
    tampered = signature[:-1] + ("A" if signature[-1] != "A" else "B")

    with pytest.raises(ValueError, match="invalid token"):
        verify_token(f"{payload_b64}.{tampered}", SECRET)


def test_verify_token_rejects_wrong_secret():
    token = create_token("jane.doe", SECRET)

    with pytest.raises(ValueError, match="invalid token"):
        verify_token(token, "other-secret")


def test_verify_token_rejects_malformed_token():
    for token in ("", "abc", "a.b.c", "not-base64!.sig"):
        with pytest.raises(ValueError, match="invalid token"):
            verify_token(token, SECRET)


def test_verify_token_rejects_expired_token():
    token = create_token("jane.doe", SECRET, ttl_seconds=-1)

    with pytest.raises(ValueError, match="expired token"):
        verify_token(token, SECRET)


@pytest.mark.parametrize(
    "payload",
    [
        ["jane.doe", 9999999999],  # payload no es dict
        {"exp": 9999999999},  # falta sub
        {"sub": "   ", "exp": 9999999999},  # sub vacio
        {"sub": 123, "exp": 9999999999},  # sub no texto
        {"sub": "jane.doe"},  # falta exp
        {"sub": "jane.doe", "exp": "9999999999"},  # exp no numerico
        {"sub": "jane.doe", "exp": True},  # bool no cuenta como numerico
        {"sub": "jane.doe", "exp": float("nan")},  # exp no finito
        {"sub": "jane.doe", "exp": float("inf")},  # exp no finito
    ],
)
def test_verify_token_validates_payload_shape(payload):
    token = _signed_token(payload)

    with pytest.raises(ValueError, match="invalid token"):
        verify_token(token, SECRET)
