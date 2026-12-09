import json
import pathlib
import re
import time
import uuid
from typing import Optional, Dict, Tuple, Any
from urllib.parse import quote, urljoin, urlparse

import httpx
from fastapi import FastAPI, HTTPException, Query, Request, Response, Cookie
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from media_api.manoda_client import ManodaClient, VALID_SECTIONS
from media_api.manoda_auth import ManodaAuth
from media_api.resolver import get_domain_headers, resolve_stream_url

app = FastAPI(
    title="PikaShow Internal API",
    description="FastAPI backend powered exclusively by manoda.co.",
    version="1.0.0",
)

app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Multi-session management: session_id -> {auth, client}
sessions: Dict[str, Dict] = {}

# In-memory TTL cache for large manoda.co catalogs: (type, channel) -> (expires_at, payload)
CATALOG_CACHE_TTL_SECONDS = 300
_catalog_cache: Dict[Tuple[str, str], Tuple[float, Any]] = {}


LIVE_TV_SNAPSHOT_PATH = pathlib.Path(__file__).resolve().parent / "media_api" / "live_tv.json"


def _load_live_tv_snapshot() -> Any:
    if LIVE_TV_SNAPSHOT_PATH.exists():
        return json.loads(LIVE_TV_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"LiveTV snapshot not found at {LIVE_TV_SNAPSHOT_PATH}")


def _get_videos_cached(client: ManodaClient, video_type: str, channel: str = "pikashow") -> Any:
    cache_key = (video_type, channel)
    now = time.time()
    cached = _catalog_cache.get(cache_key)
    if cached and cached[0] > now:
        return cached[1]
    try:
        data = client.get_videos(video_type=video_type, channel=channel)
    except Exception:
        if video_type == "live_tv":
            data = _load_live_tv_snapshot()
        else:
            raise
    if video_type == "live_tv" and (not isinstance(data, dict) or "tv" not in data):
        data = _load_live_tv_snapshot()
    if isinstance(data, dict) and ("records" in data or "series" in data or "tv" in data):
        _catalog_cache[cache_key] = (now + CATALOG_CACHE_TTL_SECONDS, data)
    return data


def get_session(session_id: Optional[str] = None) -> Dict:
    if session_id and session_id in sessions:
        return sessions[session_id]

    sid = str(uuid.uuid4())
    auth = ManodaAuth()
    client = ManodaClient(auth=auth)
    sessions[sid] = {"id": sid, "auth": auth, "client": client}

    # Bootstrap guest identity via /v1/api/report, mirroring MovieBox visitor-login
    try:
        client.report_init()
    except Exception as e:
        import logging

        logging.getLogger(__name__).warning(
            f"Manoda report bootstrap failed for session {sid}: {e}"
        )

    return sessions[sid]


@app.get("/health")
def health():
    return {"status": "ok", "service": "media-api", "upstream": "https://manoda.co"}


@app.get("/home")
def get_home(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return _get_videos_cached(s["client"], "main_page")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/bollywood")
def get_bollywood(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return _get_videos_cached(s["client"], "bollywood")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/hollywood")
def get_hollywood(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return _get_videos_cached(s["client"], "hollywood")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/series")
def get_series(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return _get_videos_cached(s["client"], "series")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/live-tv")
def get_live_tv(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return _get_videos_cached(s["client"], "live_tv")
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/v1/api/report")
def report_event(
    response: Response,
    event: str = Query(default="init"),
    version: str = Query(default="2611111"),
    channel: str = Query(default="pikashow"),
    session_id: Optional[str] = Cookie(None),
):
    s = get_session(session_id)
    if not session_id:
        response.set_cookie(key="session_id", value=s["id"], httponly=True, samesite="lax")
    try:
        return s["client"].report_init(event=event, version=version, channel=channel)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/v1/api/flash")
def get_flash(session_id: Optional[str] = Cookie(None)):
    s = get_session(session_id)
    try:
        return s["client"].get_flash()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/v1/api/videos")
def get_videos(
    response: Response,
    type: str = Query(..., description="main_page | bollywood | hollywood | series | live_tv"),
    channel: str = Query(default="pikashow"),
    session_id: Optional[str] = Cookie(None),
):
    s = get_session(session_id)
    if not session_id:
        response.set_cookie(key="session_id", value=s["id"], httponly=True, samesite="lax")
    if type not in VALID_SECTIONS:
        raise HTTPException(status_code=400, detail=f"Unsupported type '{type}'")
    try:
        return _get_videos_cached(s["client"], video_type=type, channel=channel)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/v2/resolvers/manifest")
def get_resolver_manifest(
    session_id: Optional[str] = Cookie(None),
    channel: str = Query(default="stable"),
):
    s = get_session(session_id)
    try:
        return s["client"].get_resolver_manifest(channel=channel)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"manoda.co error: {e}")


@app.get("/scripts/{provider}/sha256-{sha256_hash}.js")
def get_script(
    provider: str,
    sha256_hash: str,
    session_id: Optional[str] = Cookie(None),
):
    s = get_session(session_id)
    try:
        resp = s["client"].get_script(provider, sha256_hash)
        return Response(
            content=resp.content,
            media_type="application/javascript",
            headers={"Cache-Control": "public, max-age=3600"},
        )
    except Exception:
        raise HTTPException(status_code=404, detail="Resolver script not found")


@app.get("/resolve")
def resolve_url(
    url: str = Query(..., description="Raw Server1/Server2/LiveTV URL or encUrl"),
    season: Optional[str] = Query(default=None),
    episode: Optional[str] = Query(default=None),
    track_index: int = Query(default=0),
):
    try:
        return resolve_stream_url(url, season=season, episode=episode, track_index=track_index)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Stream resolution failed: {e}")


def _rewrite_m3u8(content: str, base_url: str, proxy_base: str, referer: str, origin: str) -> str:
    def _proxy_link(target: str) -> str:
        abs_url = urljoin(base_url, target)
        q = f"url={quote(abs_url, safe='')}"
        if referer:
            q += f"&referer={quote(referer, safe='')}"
        if origin:
            q += f"&origin={quote(origin, safe='')}"
        return f"{proxy_base}?{q}"

    lines = []
    for line in content.splitlines():
        stripped = line.strip()
        if not stripped:
            lines.append(line)
            continue
        if stripped.startswith("#"):
            # Rewrite URI="..." attributes (e.g. #EXT-X-KEY or #EXT-X-MEDIA)
            rewritten = re.sub(
                r'URI="([^"]+)"',
                lambda m: f'URI="{_proxy_link(m.group(1))}"',
                line,
            )
            lines.append(rewritten)
        else:
            lines.append(_proxy_link(stripped))
    return "\n".join(lines)


@app.get("/proxy-media")
def proxy_media(
    request: Request,
    url: str = Query(...),
    referer: str = Query(default=""),
    origin: str = Query(default=""),
):
    parsed = urlparse(url)
    req_headers = get_domain_headers(url, referer=referer, origin=origin)

    try:
        with httpx.Client(timeout=20.0, follow_redirects=True, verify=False) as client:
            resp = client.get(url, headers=req_headers)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Upstream media fetch failed: {e}")

    if resp.status_code >= 400:
        raise HTTPException(status_code=resp.status_code, detail=f"Upstream returned {resp.status_code}")

    content_type = resp.headers.get("content-type", "application/octet-stream")
    final_url = str(resp.url)
    is_m3u8 = (
        ".m3u8" in final_url.lower()
        or "mpegurl" in content_type.lower()
        or resp.content.lstrip().startswith(b"#EXTM3U")
    )

    if is_m3u8:
        proxy_base = str(request.url_for("proxy_media"))
        rewritten = _rewrite_m3u8(
            resp.text, final_url, proxy_base, referer=referer, origin=origin
        )
        return Response(content=rewritten, media_type="application/vnd.apple.mpegurl")

    # Normalize obfuscated segment MIME types (e.g. font/woff, image/svg+xml) for .ts segments
    if parsed.path.endswith(".ts") or "font/" in content_type or "image/svg" in content_type:
        content_type = "video/mp2t"

    return Response(content=resp.content, media_type=content_type)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
