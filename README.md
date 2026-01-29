# OpenSourceBrain

WhatsApp-based personal knowledge management that captures messages, classifies them with OpenAI, and stores structured records in Notion. This is the open-source, production-ready packaging of the SecondBrain implementation.

**Stack:** FastAPI (Python) • whatsapp-web.js (Node) • OpenAI API • Notion API • APScheduler • Docker Compose  
**⚠️ WhatsApp note:** whatsapp-web.js is unofficial and may violate WhatsApp’s Terms of Service. Use at your own risk.

## What’s Inside
- FastAPI backend with async handlers, rate limiting, and scheduled daily/weekly summaries
- Node.js WhatsApp bridge that forwards inbound messages and sends replies
- Notion storage abstraction for People, Projects, Ideas, and Inbox Log
- Dockerfiles for API and bridge + `docker-compose.yml` for local/prod
- Environment templates, setup + deployment guides, and open-source contribution docs

## Architecture
```
WhatsApp (web.js)  →  FastAPI (classification, storage)  →  Notion
        ↑                 |                              
        └──── webhook + responses ──── OpenAI (GPT)
```

## Quick Start (local)
Prereqs: Python 3.11+, Node 18+, OpenAI key, Notion key + four DB IDs.
```bash
cd OpenSourceBrain
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                     # fill secrets + DB IDs
cp whatsapp-bridge/.env.example whatsapp-bridge/.env  # set PYTHON_API_URL + token

# Terminal 1: API
uvicorn app.main:app --reload --port 8000

# Terminal 2: WhatsApp bridge
cd whatsapp-bridge && npm install
node index.js   # scan QR on first run
```

## Docker Compose
```bash
cd OpenSourceBrain
cp .env.example .env   # add secrets
docker-compose up --build
```
- `api` exposes `8000`; `bridge` exposes `3001`
- WhatsApp session persists in `whatsapp-bridge/.wwebjs_auth` (gitignored)

## Environment
| Variable | Required | Notes |
| --- | --- | --- |
| `OPENAI_API_KEY` | ✅ | Secret key for OpenAI |
| `NOTION_API_KEY` | ✅ | Secret key for Notion |
| `NOTION_PEOPLE_DB_ID` | ✅ | Notion People DB |
| `NOTION_PROJECTS_DB_ID` | ✅ | Notion Projects DB |
| `NOTION_IDEAS_DB_ID` | ✅ | Notion Ideas DB |
| `NOTION_INBOX_LOG_DB_ID` | ✅ | Notion Inbox Log DB |
| `YOUR_WHATSAPP_NUMBER` | ✅ | E.164 without `+` |
| `WHATSAPP_BRIDGE_TOKEN` | ✅ | Shared secret for API ↔ bridge |
| `BRIDGE_API_TOKEN` | ✅ | Token protecting bridge `/send` and `/info` |
| `WHATSAPP_BRIDGE_URL` | ✅ | API URL for bridge (e.g., `http://bridge:3001`) |
| `PYTHON_API_PORT` |  | Default `8000` |
| `NODE_BRIDGE_PORT` |  | Default `3001` |
| `CONFIDENCE_THRESHOLD` |  | Default `0.6` |
| `DAILY_SUMMARY_TIME` |  | Default `09:00` |
| `WEEKLY_SUMMARY_DAY` |  | Default `6` (Sunday) |
| `WEEKLY_SUMMARY_TIME` |  | Default `16:00` |
| `TIMEZONE` |  | Default `UTC` |

Bridge `.env.example` also supports `ALLOWED_WHATSAPP_NUMBER` to restrict inbound senders.

## API Surface
- `GET /health` – bridge + scheduler status
- `POST /webhook/whatsapp` – inbound messages (bridge → API)
- `GET /status/scheduler` – jobs and next run times

## Production Checklist
- Deploy API and bridge as separate services (Compose or equivalent) on a private network.
- Terminate TLS in front of FastAPI/bridge; never expose the bridge without auth.
- Keep secrets out of git; rotate OpenAI/Notion/bridge tokens regularly.
- Persist `.wwebjs_auth` volume so the WhatsApp session survives restarts.
- Monitor `logs/combined.log` and `/health`; alert on failures.
- Review WhatsApp ToS; for commercial use consider the official Business API.

## Contributing & Security
- See `CONTRIBUTING.md` for issues, PR flow, style, and testing expectations.
- See `SECURITY.md` for vulnerability reporting.

## License
MIT License (see `LICENSE`). You are responsible for complying with WhatsApp and platform terms.
