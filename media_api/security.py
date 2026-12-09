import hashlib
import hmac
import secrets
import time
from typing import Tuple

DEMO_HMAC_SECRET = b"educational-demo-gateway-secret"


def md5_hex(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def generate_client_token(timestamp_ms: int | None = None) -> str:
    """Mimics the X-Client-Token pattern: '<ts_ms>,<md5(reversed_ts_ms)>'."""
    ts = str(timestamp_ms or int(time.time() * 1000))
    return f"{ts},{md5_hex(ts[::-1])}"


def sign_request(method: str, path: str, timestamp: str, body: str = "") -> str:
    """Demonstrates canonical HMAC-SHA256 request signing."""
    body_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()
    canonical = f"{method.upper()}\n{path}\n{timestamp}\n{body_hash}"
    return hmac.new(DEMO_HMAC_SECRET, canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def verify_signature(method: str, path: str, timestamp: str, signature: str, body: str = "") -> bool:
    expected = sign_request(method, path, timestamp, body)
    return hmac.compare_digest(expected, signature)


def issue_bearer_token(user_id: str) -> Tuple[str, str]:
    """Issues a demo session ID and bearer token."""
    return secrets.token_urlsafe(16), f"demo.{user_id}.{secrets.token_hex(12)}"
