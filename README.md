# PikaShow Internal API & Dashboard

A full-stack project backed exclusively by `https://manoda.co` with separate endpoints for every PikaShow section (**Home**, **Bollywood**, **Hollywood**, **Series**, **LiveTV**) and client-side search, detail rendering, and server selection.

## Architecture

```
Next.js Dashboard (localhost:3001)
       │  GET /home, /bollywood, /hollywood, /series, /live-tv
       │  (client-side search, detail lookup, Server1/Server2 picker)
       ▼
FastAPI Server (localhost:8000)
       ├── media_api/manoda_client.py  (signed manoda.co HTTP client)
       ├── media_api/manoda_auth.py    (guest gaid/uuid session state)
       ├── media_api/manoda_utils.py   (HMAC-SHA256 & header builders)
       └── media_api/models.py         (VideoRecord & LiveTvRecord schemas)
```

## Prerequisites
- **Python 3.10+**
- **Node.js 18+**

## Running Locally

### 1. Start the FastAPI Backend
```powershell
cd media-api
pip install -r requirements.txt
python app.py
```
- API runs at `http://localhost:8000`
- Interactive Swagger docs: `http://localhost:8000/docs`

### 2. Start the Next.js Dashboard
```powershell
cd media-api\dashboard
npm install
npm run dev
```
- Dashboard runs at `http://localhost:3001`

## Endpoints
| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Health check |
| `GET` | `/home` | Home featured catalog (`records[]`) |
| `GET` | `/bollywood` | Bollywood catalog (`records[]`) |
| `GET` | `/hollywood` | Hollywood catalog (`records[]`) |
| `GET` | `/series` | Series catalog (`records[]`) |
| `GET` | `/live-tv` | LiveTV channel list (`tv[]`) |
| `GET` | `/v1/api/report?event=init&channel=pikashow` | App launch telemetry ping |
| `GET` | `/v1/api/flash` | Flash configuration response |
| `GET` | `/v1/api/videos?type={section}&channel=pikashow` | Unified section feed endpoint |
