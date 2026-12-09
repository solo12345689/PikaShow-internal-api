import hashlib
import hmac
import time
import uuid as _uuid
from typing import Optional
from urllib.parse import urlencode

MANODA_API_KEY = "picashow-api-secret-key"
MANODA_BASE_URL = "https://manoda.co"
MANODA_CHANNEL = "pikashow"
MANODA_VERSION = "2611111ak"
MANODA_BUILD = "2611111"
MANODA_UA = "Pikashow/2611111 (Android 13; sdk_gphone_x86_64; Channel/pikashow; gaid/{gaid}); Uuid/{uuid}"


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def md5_hex(value: str) -> str:
    return hashlib.md5(value.encode("utf-8")).hexdigest()


def generate_manoda_signature(
    method: str,
    path: str,
    timestamp: int,
    body: str = "",
    secret: str = MANODA_API_KEY,
) -> str:
    """HMAC-SHA256 signature for manoda.co /v1/api/* requests.

    Canonical string: METHOD\nPATH\ntimestamp\nbody_sha256
    """
    body_hash = sha256_hex(body) if body else ""
    canonical = f"{method.upper()}\n{path}\n{timestamp}\n{body_hash}"
    digest = hmac.new(
        secret.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256
    ).hexdigest()
    return digest


def build_v1_headers(
    method: str,
    path: str,
    timestamp: int,
    body: str = "",
    gaid: str = "",
    uuid: str = "",
) -> dict:
    """Build request headers for /v1/api/* endpoints per PikaShow docs."""
    signature = generate_manoda_signature(method, path, timestamp, body)
    ua = MANODA_UA.format(gaid=gaid or str(_uuid.uuid4()), uuid=uuid or str(_uuid.uuid4()))
    return {
        "User-Agent": ua,
        "X-API-Key": MANODA_API_KEY,
        "X-Timestamp": str(timestamp),
        "X-Signature": signature,
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
    }


def build_v2_headers(
    method: str,
    path: str,
    timestamp: int,
    body: str = "",
    uuid: str = "",
) -> dict:
    """Build request headers for /v2/resolvers/* and /scripts/* endpoints."""
    signature = generate_manoda_signature(method, path, timestamp, body)
    ua = f"Pikashow/{MANODA_BUILD} (Android 13; sdk_gphone_x86_64; Channel/pikashow; gaid/{str(_uuid.uuid4())}); Uuid/{uuid or str(_uuid.uuid4())}"
    return {
        "User-Agent": ua,
        "x-timestamp": str(timestamp),
        "x-signature": signature,
        "x-channel": MANODA_CHANNEL,
        "x-version": MANODA_VERSION,
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
    }


def now_epoch_seconds() -> int:
    return int(time.time())
