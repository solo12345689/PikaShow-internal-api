# PikaShow - Official API & Protocol Documentation

This document outlines the internal communication protocol, request signing headers, catalog structure, and client-side JS stream resolution pipeline of the PikaShow Android application (build `2611111` / UI `1.0.0`), discovered via live HAR traffic captures and downloaded resolver plugins.

## What's New in Build `2611111` (`manoda.co` & JS Resolver Architecture)
Live traffic captures reveal a signed bulk-catalog + client-side JS plugin architecture:
*   **Primary API Host:** `https://manoda.co`
*   **Bulk Section Feeds (`/v1/api/videos`):** The app downloads entire category catalogs (`main_page`, `bollywood`, `hollywood`, `series`, `live_tv`) in single `GET` requests rather than paginated/detail/search endpoints.
*   **Client-Side Search & Detail Pages:** Because full catalogs are downloaded upfront, title search and detail-page rendering happen **locally on the client** with no `/search` or `/details/{id}` API calls.
*   **Dynamic JS Resolver System (`/v2/resolvers/manifest`):** Instead of server-side scraping per play click, the app fetches a SHA-256–pinned manifest (`manifest_version: 5`) and downloads client-side JavaScript plugins (`Layer A` for XOR URL decoding, `Layer B` for embed/playlist resolution).
*   **Dual Firebase Remote Config Projects:** Uses project `569238453140` (`pikashow-mod`) for modern ad/player/channel flags and project `496797426897` for legacy fallback config (`cert`, `app`, `f`).

---

## 1. Client Identity & Headers

The `manoda.co` API enforces strict custom identity, timestamp, and signature headers on all `/v1/api/*`, `/v2/resolvers/*`, and `/scripts/*` requests.

### **Primary Request Headers (`/v1/api/*`)**
| Header | Value / Format | Purpose |
| :--- | :--- | :--- |
| `User-Agent` | `Pikashow/2611111 (Android 13; sdk_gphone_x86_64; Channel/pikashow; gaid/<uuid>); Uuid/<uuid>` | Primary client, OS, channel, and device identity. |
| `X-API-Key` | `picashow-api-secret-key` | Static API key required on `/v1/api/*` endpoints. |
| `X-Timestamp` | `<unix_epoch_seconds>` (e.g., `1796750419`) | Request timestamp used in signature validation. |
| `X-Signature` | `<64-char hex digest>` | SHA-256 / HMAC-SHA256 request verification signature. |
| `If-None-Match` | `""` or ETag string | Conditional caching header on `/v1/api/videos`. |
| `Accept-Encoding` | `gzip` | Compressed JSON catalog delivery. |

### **Resolver & Script Headers (`/v2/resolvers/*`, `/scripts/*`)**
| Header | Value / Format | Purpose |
| :--- | :--- | :--- |
| `User-Agent` | `Pikashow/2611111 (...); Uuid/<uuid>` | Client identity (requires populated `gaid` and `Uuid`). |
| `x-timestamp` | `<unix_epoch_seconds>` | Lowercase timestamp header for v2/script routes. |
| `x-signature` | `<64-char hex digest>` | Lowercase request signature. |
| `x-channel` | `pikashow` | Distribution channel identifier. |
| `x-version` | `2611111ak` | App build/bridge version tag. |

### **Playback & CDN Headers (Layer B / WebView)**
Stream resolution and segment fetching switch User-Agents across stages to match upstream player/CDN expectations:
*   **Embed Page & Playlist POST (`quske451vub.com`)**:
    *   `User-Agent`: Android WebView (`Mozilla/5.0 (Linux; Android 13; ... wv) ... Chrome/103.0.5060.71 Mobile Safari/537.36`)
    *   `Origin` / `Referer`: `https://quske451vub.com` / `https://quske451vub.com/play/{id}?d=allmovielandapp.app`
    *   `X-CSRF-TOKEN`: Extracted from `pcData.key` in player HTML
*   **HLS Manifest & `.ts` Segment Fetch (`lizer123.site`, `forest2white.site`, `cdn30092.quske451vub.com`)**:
    *   `User-Agent`: `Mozilla/5.0 (iPhone; CPU iPhone OS 13_5_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/13.1.1 Mobile/15E148 Safari/604.1`
    *   `Origin`: `https://quske451vub.com`
    *   `Referer`: `https://quske451vub.com/`

---

## 2. Core API Endpoints (`https://manoda.co`)

### **Telemetry & Configuration**
*   **Device Init / Report**: `GET /v1/api/report`
    *   *Params*: `event=init`, `uuid={uuid}`, `gaid={gaid}`, `version=2611111`, `channel=pikashow`
    *   *Returns*: HTTP `200` (empty body). Registers/logs session initialization.
*   **Flash Config**: `GET /v1/api/flash`
    *   *Returns*: `{"code":200,"message":"获取flash配置成功","data":{"flash":""}}`

### **Catalog & Live TV Feeds**
*   **Fetch Section Catalog**: `GET /v1/api/videos`
    *   *Params*: `type={section}`, `channel=pikashow`
    *   *Supported `type` values*:
        *   `main_page`: Featured home feed (~11.4 KB, 20 items).
        *   `bollywood`: Full Bollywood movie catalog (~3.57 MB).
        *   `hollywood`: Full Hollywood movie catalog (~6.07 MB).
        *   `series`: Full TV/Web series catalog (~18.83 MB).
        *   `live_tv`: Full Live TV channel list (~9.3 KB, 38 channels).

#### Movie / Content Record Schema (`records[]`)
```json
{
  "so": 100281,
  "t": "Maatrubhumi:  May War Rest in Peace",
  "y": 2026,
  "g": "Action,Drama,History",
  "s": "0",
  "co": 1,
  "f": 0,
  "l": 0,
  "c": "https://img.elochkaigolochla.com/340-500/Images/Main/Poster/2497/074228b0e2f0b5203d9bf6fef320f64a.jpg",
  "tg": "HD",
  "ci": "0",
  "detail": [
    { "url": "https://quske451vub.com/play/ftt27610832?d=pikachu.app&?sinku" }
  ],
  "clientUrls": [
    { "label": "Server1", "url": "https://quske451vub.com/play/ftt27610832?d=pikachu.app&?sinku" },
    { "label": "Server2", "url": "https://kitaiskipidarmot.site/getm3u8/80L5ZA9Q" }
  ]
}
```
*   **Poster CDN**: `https://img.elochkaigolochla.com` (also observed: `image.tmdb.org`, `m.media-amazon.com`).
*   **Detail Page & Search Behavior**: Because the entire catalog JSON is downloaded per section, **detail views and search queries run locally on the client** against cached `records[]` without additional API requests.

#### Live TV Record Schema (`tv[]`)
```json
{
  "s": 31,
  "t": "DD News",
  "url": "https://www.youtube.com/embed/llE9XzYrYBs?autoplay=1&?sinku",
  "r": "",
  "l": "",
  "ca": 3,
  "a": "",
  "c": "https://i.imgur.com/cyO2KQw_d.webp?maxwidth=640&shape=thumb&fidelity=medium"
}
```
*   **Stream Formats**: Direct YouTube embeds (`youtube.com/embed/...`), Google DAI SSAI HLS (`dai.google.com/linear/hls/event/.../master.m3u8`), and direct broadcaster `.m3u8` feeds (`feeds.intoday.in/...`).
*   **Channel Icon CDN**: `https://i-cdn-0.lop3sdisdq5.com/images/{id}.png` and `i.imgur.com`.

---

## 3. Dynamic JS Resolver Architecture (`/v2/resolvers/manifest`)

To fix broken scrapers over-the-air without updating the APK, PikaShow downloads versioned JavaScript plugins from `manoda.co`.

### **Manifest Endpoint**
*   **Get Resolver Manifest**: `GET /v2/resolvers/manifest?channel=stable`
    *   *Returns*: JSON (`schema_version: 1`, `manifest_version: 5`) containing `providers[]`:

| Provider ID | Kind | Version | Purpose |
| :--- | :--- | :--- | :--- |
| `bollywood_layer_a` | `layer_a` | `1.0.0` | Decodes encrypted movie source (`encUrl`) into `clientUrls`. |
| `hollywood_layer_a` | `layer_a` | `1.0.0` | Same movie engine as `bollywood_layer_a`. |
| `series_layer_a` | `layer_a` | `1.0.0` | Decodes per-episode encrypted source (`encU`) into `clientUrls`. |
| `bollywood` | `script` | `1.0.3` | Resolves a decoded `Server1`/`Server2` URL into playable `.m3u8` + headers (`playback_alias: "Quasar"`). |
| `hollywood` | `script` | `1.0.3` | Resolves Hollywood stream URLs into playable `.m3u8` + headers. |
| `series` | `script` | `1.0.3` | Resolves Series embed/episode/language trees into playable `.m3u8` + headers. |

Each provider specifies `script_path` (e.g., `/scripts/bollywood/sha256-{hash}.js`), `sha256`, `size_bytes`, `min_bridge_api: 1`, `max_bridge_api: 14`, and rollout buckets.

---

## 4. Stream Resolution Pipeline (Layer A & Layer B)

### **Phase 1: Layer A (Client-Side Source Decoding)**
When raw encrypted strings (`encUrl` for movies, `encU` for series) are supplied instead of plaintext `clientUrls`, the `*_layer_a` plugin executes:
1. `xorDecode` using key `[12425, 12327]`.
2. Domain/path substitutions (`replaceXplay`, `replaceSt`, `replaceVWithE` — fetching `xplay`/`st` config if not prefetched).
3. Split by `$` (`splitByDollarSign`) to produce `clientUrls: [{ label: "Server1", url: "..." }, { label: "Server2", url: "..." }]`.
4. *(Series difference)*: Domain substitution runs on the full decoded season string and per `$`-segment, and `/v/` → `/e/` replacement applies only to the first occurrence.

### **Phase 2: Layer B Dispatch (`Server1` vs. `Server2`)**
The Layer B plugin (`bollywood`, `hollywood`, `series`) inspects the selected server URL:
*   **Direct / `Server2` Path** (URLs *without* `pikachu.app&?sinku` or `/play/`, e.g., `https://kitaiskipidarmot.site/getm3u8/80L5ZA9Q`):
    *   Treated as a direct `.m3u8` / `getm3u8` manifest; fetches the master playlist and parses `RESOLUTION=` variants.
*   **Embed / `Server1` Path** (URLs containing `pikachu.app&?sinku` or `/play/`, e.g., `https://quske451vub.com/play/ftt27610832?d=pikachu.app&?sinku`):
    1. **HTML Extraction**: `GET https://quske451vub.com/play/{id}?d=allmovielandapp.app` → extracts `p3` (`PC_REGEX`) or `new HDVBPlayer({...})` (`PLAYER_REGEX`) to obtain `pcData.file` and `pcData.key`.
    2. **Playlist POST**: `POST https://quske451vub.com/playlist/{token}` (with `X-CSRF-TOKEN: pcData.key`, `Origin`, and `Referer`). Response is classified as:
        *   String containing `.m3u8` → direct `playUrl` (movies).
        *   `[{title, folder}]` → series season/episode tree → triggers 3rd `POST` (`~`-file) → `.m3u8`.
        *   `[{title, file}]` → multi-language audio selector → triggers 3rd `POST` (`~`-file) → `.m3u8`.
    3. **CDN Playback & Redirects**:
        *   `lizer123.site/getm3u8/{id}` → `lizer123.site/stream/{base64_path}` (`.m3u8`).
        *   `i-arch-400.quske451vub.com/...` → `302 Redirect` → `cdn30092.quske451vub.com/...` (`.m3u8` and `segment*.ts` with `md5` & `expires` query params).
        *   `forest2white.site/ts/{encoded}.html&id=` → `.ts` video segments served with obfuscated MIME types (`font/woff`, `font/woff2`, `image/svg+xml`, `application/xml`).

---

## 5. Complete `manoda.co` & Upstream Endpoint Map

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/v1/api/report?event=init&uuid=...&gaid=...&version=2611111&channel=pikashow` | App launch / device telemetry ping. |
| `GET` | `/v1/api/videos?type=main_page&channel=pikashow` | Home featured catalog (`records[]`). |
| `GET` | `/v1/api/videos?type=bollywood&channel=pikashow` | Full Bollywood movie catalog. |
| `GET` | `/v1/api/videos?type=hollywood&channel=pikashow` | Full Hollywood movie catalog. |
| `GET` | `/v1/api/videos?type=series&channel=pikashow` | Full TV/Web series catalog. |
| `GET` | `/v1/api/videos?type=live_tv&channel=pikashow` | Full Live TV channel list (`tv[]`). |
| `GET` | `/v1/api/flash` | Flash configuration endpoint. |
| `GET` | `/v2/resolvers/manifest?channel=stable` | JS resolver plugin manifest (`manifest_version: 5`). |
| `GET` | `/scripts/{provider}/sha256-{hash}.js` | Download SHA-256–pinned Layer A or Layer B JS plugin. |
| `GET` | `https://quske451vub.com/play/{id}?d=allmovielandapp.app` | Player embed HTML containing `HDVBPlayer` / `p3` config. |
| `POST` | `https://quske451vub.com/playlist/{token}` | Resolves embed config to `.m3u8` or episode/language JSON. |

---

## 6. Firebase Remote Config & Auxiliary Services

The app queries **two** separate Firebase Remote Config projects on startup:

### **Project `569238453140` (`pikashow-mod`)**
*   **Endpoint**: `POST https://firebaseremoteconfig.googleapis.com/v1/projects/569238453140/namespaces/firebase:fetch`
*   **Key Config Flags**:
    *   `ad_banner_enabled`, `ad_config`, `ad_direct_config`, `ad_banner_direct_config`, `ad_native_video_pause_enabled`, `live_tv_show_ad_channels`
    *   `dynamic_channel`: Maps OTT-branded UI categories (`Netflix Movie`, `Netflix Series`, `Disney Moive`, `Prime Video`, etc.).
    *   Player/UX controls: `msu8_from_js`, `enable_vp`, `force_exo_use_lowest_bitrate`, `video_player_pkgname`, `video_server_index_offset`, `video_webview_link_keyword`, `update_config`, `shortcut_config`.

### **Project `496797426897` (Legacy / Fallback)**
*   **Endpoint**: `POST https://firebaseremoteconfig.googleapis.com/v1/projects/496797426897/namespaces/firebase:fetch`
*   **Key Config Flags**:
    *   `cert`: `"Canary$Packet$Fiddler$ZAP$Burp"` (proxy/packet-capture tool detection keywords).
    *   `app`: Legacy APK download URL (`https://cdn3.bluestacks.com/bluestacks-app-store/Internal/com.offshore.pikachu.android/Google/10.8.2/com.offshore.pikachu.apk`).
    *   `f`: Legacy XOR-obfuscated banner JSON (`"メこヽしヺ〝ウ..."`).
    *   `ads`, `announcement`, `emb`, `error`.

---

## 7. Ad Mediation & Telemetry SDKs (Observed in HARs)
*   **Ad Networks**: AppLovin (`ms4.applovin.com`, `d.applovin.com`, `res1.applovin.com`), Vungle / Liftoff (`events.ads.vungle.com`, `logs.ads.vungle.com`, `cdn.liftoff-creatives.io`), Unity Ads (`gateway.unityads.unity3d.com`), and Mintegral (`configure.rayjump.com`, `hybird.mtgglobals.com`).
*   **Firebase & Google Services**: Firebase Installations (`projects/pikashow-mod/installations`), Crashlytics (`firebase-settings.crashlytics.com`), and YouTube/Android C2DM telemetry.
