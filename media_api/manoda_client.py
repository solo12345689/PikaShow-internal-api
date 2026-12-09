import httpx
import logging
from typing import Any, Optional
from urllib.parse import urlencode

from .manoda_auth import ManodaAuth
from .manoda_utils import (
    MANODA_BASE_URL,
    MANODA_CHANNEL,
    MANODA_VERSION,
    build_v1_headers,
    build_v2_headers,
    now_epoch_seconds,
)

logger = logging.getLogger(__name__)

VALID_SECTIONS = {"main_page", "bollywood", "hollywood", "series", "live_tv"}


class ManodaClient:
    """HTTP client for manoda.co, mirroring the MovieBox client pattern.

    Signs every request with HMAC-SHA256 (X-Signature / x-signature) and
    attaches the PikaShow identity headers documented in OFFICIAL_API_DOCUMENTATION.md.
    """

    BASE_URL = MANODA_BASE_URL

    def __init__(self, auth: Optional[ManodaAuth] = None):
        self.auth = auth or ManodaAuth()
        self.session = httpx.Client(timeout=15.0, follow_redirects=True)

    def get_headers(
        self,
        method: str,
        path: str,
        body: str = "",
        resolver: bool = False,
    ) -> dict:
        timestamp = now_epoch_seconds()
        if resolver:
            return build_v2_headers(
                method, path, timestamp, body, uuid=self.auth.uuid
            )
        return build_v1_headers(
            method, path, timestamp, body, gaid=self.auth.gaid, uuid=self.auth.uuid
        )

    def request(
        self,
        method: str,
        endpoint: str,
        params: Optional[dict] = None,
        resolver: bool = False,
        **kwargs: Any,
    ) -> dict:
        """Send a signed request to manoda.co with optional path healing."""
        if params is None:
            params = {}

        url = f"{self.BASE_URL}{endpoint}"
        body_str = ""
        if kwargs.get("json") is not None:
            import json as _json

            body_str = _json.dumps(kwargs["json"], separators=(",", ":"))

        headers = self.get_headers(method, endpoint, body_str, resolver=resolver)
        headers["Host"] = "manoda.co"

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                content=body_str if method.upper() in ("POST", "PUT") else None,
                headers=headers,
                timeout=kwargs.get("timeout", 15),
            )
        except httpx.RequestError as e:
            logger.error(f"Manoda request exception: {e}")
            return {"code": 500, "msg": str(e), "data": {}}

        # Path healing: retry without /v1/api prefix on 404, mirroring MovieBox
        if response.status_code == 404 and "/v1/api" in endpoint:
            alt_endpoint = endpoint.replace("/v1/api", "")
            alt_url = f"{self.BASE_URL}{alt_endpoint}"
            alt_headers = self.get_headers(method, alt_endpoint, body_str, resolver=resolver)
            alt_headers["Host"] = "manoda.co"
            logger.info(f"Retrying with healed path: {alt_endpoint}")
            response = self.session.request(
                method=method,
                url=alt_url,
                params=params,
                content=body_str if method.upper() in ("POST", "PUT") else None,
                headers=alt_headers,
                timeout=kwargs.get("timeout", 15),
            )

        try:
            return response.json()
        except Exception:
            text = response.text
            if text.strip().lower() == "ok":
                return {"code": 200, "msg": "ok", "data": {}}
            return {"code": response.status_code, "msg": text[:200], "data": {}}

    def report_init(
        self, event: str = "init", version: str = "2611111", channel: str = "pikashow"
    ) -> dict:
        """Device init / telemetry ping: GET /v1/api/report."""
        params = {
            "event": event,
            "uuid": self.auth.uuid,
            "gaid": self.auth.gaid,
            "version": version,
            "channel": channel,
        }
        return self.request("GET", "/v1/api/report", params=params)

    def get_flash(self) -> dict:
        """Flash config: GET /v1/api/flash."""
        return self.request("GET", "/v1/api/flash")

    def get_videos(self, video_type: str, channel: str = "pikashow") -> dict:
        """Fetch section catalog: GET /v1/api/videos?type={section}."""
        if video_type not in VALID_SECTIONS:
            raise ValueError(f"Unsupported type '{video_type}'")
        params = {"type": video_type, "channel": channel}
        return self.request("GET", "/v1/api/videos", params=params, timeout=60)

    def get_resolver_manifest(self, channel: str = "stable") -> dict:
        """JS resolver plugin manifest: GET /v2/resolvers/manifest."""
        params = {"channel": channel}
        return self.request(
            "GET", "/v2/resolvers/manifest", params=params, resolver=True
        )

    def get_script(self, provider: str, sha256_hash: str) -> httpx.Response:
        """Download a SHA-256-pinned JS plugin: GET /scripts/{provider}/sha256-{hash}.js."""
        endpoint = f"/scripts/{provider}/sha256-{sha256_hash}.js"
        timestamp = now_epoch_seconds()
        body_str = ""
        headers = build_v2_headers("GET", endpoint, timestamp, body_str, uuid=self.auth.uuid)
        headers["Host"] = "manoda.co"
        url = f"{self.BASE_URL}{endpoint}"
        return self.session.get(url, params={}, headers=headers, timeout=15)
