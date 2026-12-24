import base64
import hashlib
import hmac
import json
import math
import time

# Validez por defecto de los tokens de acceso (en segundos).
TOKEN_TTL_SECONDS = 3600


def _b64encode(data: bytes) -> str:
    """Codifica bytes a base64url sin relleno (=)."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(text: str) -> bytes:
    """Decodifica base64url reponiendo el relleno (=) si falta."""
    padding = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + padding)


def _sign(payload_b64: str, secret: str) -> str:
    """Calcula la firma HMAC-SHA256 del payload codificado."""
    digest = hmac.new(
        secret.encode("utf-8"),
        payload_b64.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _b64encode(digest)


def create_token(username, secret, ttl_seconds=TOKEN_TTL_SECONDS):
    """Crea un token firmado con HMAC-SHA256: '<payload>.<firma>'."""
    if not username or not secret:
        raise ValueError("username and secret are required")
    payload = {"sub": username, "exp": int(time.time()) + ttl_seconds}
    payload_b64 = _b64encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    return f"{payload_b64}.{_sign(payload_b64, secret)}"


def verify_token(token, secret):
    """Valida firma, forma del payload y vencimiento; devuelve el username."""
    if not isinstance(token, str) or not isinstance(secret, str) or not secret:
        raise ValueError("invalid token")
    parts = token.split(".")
    if len(parts) != 2:
        raise ValueError("invalid token")
    payload_b64, signature = parts
    try:
        expected = _sign(payload_b64, secret)
    except ValueError:
        raise ValueError("invalid token") from None
    if not hmac.compare_digest(signature, expected):
        raise ValueError("invalid token")
    try:
        payload = json.loads(_b64decode(payload_b64))
    except (ValueError, TypeError):
        raise ValueError("invalid token") from None
    if not isinstance(payload, dict):
        raise ValueError("invalid token")
    subject = payload.get("sub")
    expires = payload.get("exp")
    if not isinstance(subject, str) or not subject.strip():
        raise ValueError("invalid token")
    if isinstance(expires, bool) or not isinstance(expires, (int, float)):
        raise ValueError("invalid token")
    if not math.isfinite(expires):
        raise ValueError("invalid token")
    if expires <= time.time():
        raise ValueError("expired token")
    return subject
