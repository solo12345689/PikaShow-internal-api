import json
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

import httpx

WEBVIEW_UA = (
    "Mozilla/5.0 (Linux; Android 13; sdk_gphone_x86_64 Build/TE1A.220922.010; wv) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/103.0.5060.71 Mobile Safari/537.36"
)
SAFARI_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 13_5_1 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Mobile/15E148 Safari/604.1"
)
EXOPLAYER_UA = "null/2611111 (Linux;Android 13) ExoPlayerLib/2.18.1"
DALVIK_UA = "Dalvik/2.1.0 (Linux; U; Android 13; sdk_gphone_x86_64 Build/TE1A.220922.010)"
CHROME_MAC_UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_6) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/88.0.4324.150 Safari/537.36"
)

_EXO_DOMAINS = {
    "mainstr.site", "www.aparat.com", "was-erkmtlkhr.herokuapp.com", "llvod.mxplay.com",
    "nocokies.site", "hunstream.hungama.com", "mainint.site", "s2.content.video.llnw.net",
    "rest-as.ott.kaltura.com", "streaming.sonyliv.com", "vuclip-a.akamaihd.net",
    "i-cdn-0.awsindstream.com", "streamsb.tv", "plus2.uhub.com", "voe.sx", "archive.org",
}
_DALVIK_DOMAINS = {
    "thjumain.site", "drive.google.com", "dl.downlodfilm.ir", "cdn81.turkturk.net",
    "moviespur.pw", "d1o5oepmonzgud.cloudfront.net", "amzuser0828.shareink.net",
    "awsindatream.com", "buz.drivelicker.xyz",
}


def get_domain_headers(stream_url: str, referer: str = "", origin: str = "") -> Dict[str, str]:
    """Return per-CDN User-Agent and Referer/Origin headers matching bollywood.js getDomainRules."""
    host = urlparse(stream_url).hostname or ""
    if host in _EXO_DOMAINS:
        headers: Dict[str, str] = {"User-Agent": EXOPLAYER_UA, "Connection": "Keep-Alive"}
    elif host in _DALVIK_DOMAINS:
        headers = {"User-Agent": DALVIK_UA, "Connection": "Keep-Alive"}
    elif host == "streamtape.site":
        headers = {"User-Agent": CHROME_MAC_UA, "Connection": "Keep-Alive"}
    else:
        headers = {"User-Agent": SAFARI_UA}
        if referer:
            headers["Referer"] = referer
        elif host:
            headers["Referer"] = f"https://{host}/"
        if origin:
            headers["Origin"] = origin
        elif host:
            headers["Origin"] = f"https://{host}"
    return headers

LAYER_A_XOR = (12425, 12327)


def xor_decode(encrypted: str) -> str:
    """Symmetric 2-byte XOR decoder matching PikaShow Layer A plugins."""
    return "".join(chr(ord(ch) ^ LAYER_A_XOR[i % 2]) for i, ch in enumerate(encrypted))


def decode_layer_a(
    encrypted_source: str,
    is_series: bool = False,
    xplay: str = "https://awsindstream.com",
    st: str = "streamtape.com",
) -> List[Dict[str, str]]:
    """Decode encUrl / encU into [{label, url}] matching Layer A plugins."""
    if not encrypted_source:
        return []
    decoded = xor_decode(encrypted_source)
    decoded = decoded.replace("https://awsindstream.com", xplay, 1)
    decoded = decoded.replace("streamtape.com", st, 1)
    if "/v/" in decoded:
        decoded = decoded.replace("/v/", "/e/", 1)

    parts = [s.strip().replace("\n", "") for s in decoded.split("$") if s.strip()]
    if is_series:
        parts = [
            p.replace("https://awsindstream.com", xplay, 1).replace("streamtape.com", st, 1)
            for p in parts
        ]

    result: List[Dict[str, str]] = []
    server1_found = False
    server_idx = 2
    for u in parts:
        if not server1_found and "pikachu.app&?sinku" in u:
            result.append({"label": "Server1", "url": u})
            server1_found = True
        else:
            result.append({"label": f"Server{server_idx}", "url": u})
            server_idx += 1

    if len(result) > 1:
        result = [item for item in result if "/watch/" not in item["url"]]
    return result


def _normalize_youtube_embed(url: str) -> Optional[str]:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if "youtube.com" in host or "youtu.be" in host:
        if "/embed/" in parsed.path:
            return url.replace("&?sinku", "").replace("?sinku", "")
        if "/live/" in parsed.path:
            vid = parsed.path.split("/live/")[-1].split("/")[0]
            return f"https://www.youtube.com/embed/{vid}?autoplay=1"
        if "youtu.be" in host:
            vid = parsed.path.lstrip("/").split("/")[0]
            return f"https://www.youtube.com/embed/{vid}?autoplay=1"
    return None


def _extract_player_config(html: str) -> Optional[Dict[str, Any]]:
    patterns = [
        r"let\s+p3\s*=\s*(\{.*?\});",
        r"var\s+p3\s*=\s*(\{.*?\});",
        r"pcData\s*=\s*(\{.*?\});",
        r"new\s+HDVBPlayer\s*\(\s*(\{.*?\})\s*\)",
    ]
    for pat in patterns:
        m = re.search(pat, html, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except Exception:
                continue
    return None


def _resolve_playlist_item(
    client: httpx.Client,
    origin: str,
    referer: str,
    csrf_key: str,
    file_token: str,
) -> Optional[str]:
    if not file_token:
        return None
    if file_token.startswith(("http://", "https://")) and "/playlist/" not in file_token:
        return file_token

    if file_token.startswith(("http://", "https://")):
        candidates = [file_token]
    else:
        clean = file_token.lstrip("/")
        if clean.endswith(".txt"):
            candidates = [f"{origin}/playlist/{clean}"]
        else:
            candidates = [f"{origin}/playlist/{clean}.txt", f"{origin}/playlist/{clean}"]

    for playlist_url in candidates:
        resp = client.post(
            playlist_url,
            headers={
                "User-Agent": WEBVIEW_UA,
                "Origin": origin,
                "Referer": referer,
                "X-CSRF-TOKEN": csrf_key,
            },
        )
        if resp.status_code == 404:
            continue
        resp.raise_for_status()
        text = resp.text.strip()
        if text.startswith('"') and text.endswith('"'):
            try:
                text = json.loads(text)
            except Exception:
                pass
        if isinstance(text, str) and (".m3u8" in text or text.startswith(("http://", "https://"))):
            return text
    return None


def resolve_stream_url(
    raw_url: str,
    season: Optional[str] = None,
    episode: Optional[str] = None,
    track_index: int = 0,
) -> Dict[str, Any]:
    """Resolve a PikaShow Server1/Server2/LiveTV URL (or XOR-encoded source) into a playable stream."""
    if raw_url and not raw_url.startswith(("http://", "https://")):
        decoded_servers = decode_layer_a(raw_url, is_series=bool(season or episode))
        if decoded_servers:
            raw_url = decoded_servers[0]["url"]

    yt = _normalize_youtube_embed(raw_url)
    if yt:
        return {"type": "iframe", "url": yt}

    if ".mp4" in raw_url.lower() and "/play/" not in raw_url:
        return {"type": "mp4", "url": raw_url}

    # Embed / Server1 path (e.g. https://hetka452fer.com/play/ftt27610832?d=pikachu.app&?sinku)
    if "/play/" in raw_url or "pikachu.app" in raw_url:
        embed_url = raw_url.replace("d=pikachu.app", "d=allmovielandapp.app")
        embed_url = embed_url.replace("&?sinku", "").replace("?sinku", "")
        parsed = urlparse(embed_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"

        with httpx.Client(timeout=20.0, follow_redirects=True, verify=False) as client:
            r1 = client.get(
                embed_url,
                headers={"User-Agent": WEBVIEW_UA, "Referer": f"{origin}/"},
            )
            r1.raise_for_status()
            cfg = _extract_player_config(r1.text)
            if not cfg or not cfg.get("file") or not cfg.get("key"):
                raise ValueError("Could not extract player config (file/key) from embed page")

            file_url = cfg["file"]
            csrf_key = cfg["key"]

            if file_url.startswith("~"):
                direct_m3u8 = _resolve_playlist_item(
                    client, origin, embed_url, csrf_key, file_url
                )
                if direct_m3u8:
                    return {
                        "type": "hls",
                        "url": direct_m3u8,
                        "referer": f"{origin}/",
                        "origin": origin,
                    }
                file_url = f"{origin}/playlist/{file_url}.txt"
            elif not file_url.startswith("http"):
                file_url = urljoin(origin, file_url)

            r2 = client.post(
                file_url,
                headers={
                    "User-Agent": WEBVIEW_UA,
                    "Origin": origin,
                    "Referer": embed_url,
                    "X-CSRF-TOKEN": csrf_key,
                },
            )
            r2.raise_for_status()

            body_text = r2.text.strip()
            try:
                payload = r2.json()
            except Exception:
                payload = body_text

            if isinstance(payload, str) and ".m3u8" in payload:
                return {
                    "type": "hls",
                    "url": payload,
                    "referer": f"{origin}/",
                    "origin": origin,
                }

            if isinstance(payload, list) and len(payload) > 0:
                tracks: List[Dict[str, str]] = []

                def _collect_audio_or_files(node_list: list, prefix: str = "") -> None:
                    for item in node_list:
                        if not isinstance(item, dict):
                            continue
                        t_label = str(item.get("title", "")).strip()
                        label = f"{prefix} - {t_label}".strip(" -") if prefix else t_label
                        if item.get("file"):
                            tracks.append({"title": t_label or label or "Default", "file": item["file"]})
                        elif isinstance(item.get("folder"), list):
                            _collect_audio_or_files(item["folder"], label)

                # Navigate Season -> Episode -> Audio if structured as nested folders
                has_folders = any(isinstance(e, dict) and isinstance(e.get("folder"), list) for e in payload)
                if has_folders:
                    season_nodes = [
                        e for e in payload
                        if isinstance(e, dict) and (
                            not season
                            or str(e.get("id", "")) == str(season)
                            or f"season {season}".lower() in str(e.get("title", "")).lower()
                        )
                    ] or [e for e in payload if isinstance(e, dict)]

                    ep_nodes: list = []
                    for s_node in season_nodes:
                        s_folder = s_node.get("folder") or []
                        matched_eps = [
                            ep for ep in s_folder
                            if isinstance(ep, dict) and (
                                not episode
                                or str(ep.get("episode", "")) == str(episode)
                                or str(ep.get("id", "")).endswith(f"-{episode}")
                                or f"{episode} episode" in str(ep.get("title", "")).lower()
                            )
                        ]
                        ep_nodes.extend(matched_eps or [ep for ep in s_folder if isinstance(ep, dict)])

                    _collect_audio_or_files(ep_nodes)
                else:
                    _collect_audio_or_files(payload)

                if tracks:
                    safe_idx = max(0, min(track_index, len(tracks) - 1))
                    resolved_url = _resolve_playlist_item(
                        client, origin, embed_url, csrf_key, tracks[safe_idx]["file"]
                    )
                    if resolved_url:
                        return {
                            "type": "hls",
                            "url": resolved_url,
                            "referer": f"{origin}/",
                            "origin": origin,
                            "tracks": [t["title"] for t in tracks],
                            "trackIndex": safe_idx,
                        }

            raise ValueError("Playlist endpoint did not return a playable .m3u8 URL")

    # Direct / Server2 / LiveTV HLS (.m3u8 or getm3u8)
    parsed = urlparse(raw_url)
    origin = f"{parsed.scheme}://{parsed.netloc}"
    return {
        "type": "hls",
        "url": raw_url,
        "referer": f"{origin}/",
        "origin": origin,
    }
