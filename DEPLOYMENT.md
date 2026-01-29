# Deployment Guide (OpenSourceBrain)

FastAPI API and WhatsApp bridge run as separate services. Deploy them together and keep the bridge private/authenticated.

## Prereqs
- OpenAI API key with credit
- Notion integration + four database IDs (People, Projects, Ideas, Inbox Log)
- WhatsApp account for whatsapp-web.js (unofficial)
- Container host (Docker Compose, Railway, Render, VPS, etc.)

## Environment Variables
Set these for both services (see `.env.example` and `whatsapp-bridge/.env.example`):
- `OPENAI_API_KEY`, `NOTION_API_KEY`, `NOTION_*_DB_ID`
- `YOUR_WHATSAPP_NUMBER`
- `WHATSAPP_BRIDGE_TOKEN` (API → bridge)
- `BRIDGE_API_TOKEN` (protects bridge `/send` and `/info`)
- `WHATSAPP_BRIDGE_URL` (API uses this; e.g., `http://bridge:3001`)
- Optional: `ALLOWED_WHATSAPP_NUMBER` on the bridge to restrict inbound numbers

## Option A: Docker Compose (recommended)
```bash
cd OpenSourceBrain
cp .env.example .env
cp whatsapp-bridge/.env.example whatsapp-bridge/.env
# fill in secrets and IDs
docker-compose up --build -d
```
- `api` listens on `8000`; `bridge` on `3001`
- Volumes: `whatsapp-bridge/.wwebjs_auth` persists session
- Health checks: `http://localhost:8000/health`, `http://localhost:3001/status`

## Option B: Railway
1. Push repo to GitHub.
2. Create two services from the same repo:
   - **API service**: build `pip install -r requirements.txt`; start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
   - **Bridge service**: build `cd whatsapp-bridge && npm install`; start `node index.js`.
3. Set env vars on both services (share tokens/IDs; API uses `WHATSAPP_BRIDGE_URL=http://<bridge-service>:3001`).
4. Expose only the API publicly; keep the bridge private/internal.

## Option C: Render
Create two web services:
- **API**  
  - Build: `pip install -r requirements.txt`  
  - Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Bridge**  
  - Build: `cd whatsapp-bridge && npm install`  
  - Start: `node index.js`
- Env vars: same as Railway; set `PYTHON_API_URL` on the bridge to the API’s internal URL.

## Option D: VPS
```bash
git clone <repo> OpenSourceBrain && cd OpenSourceBrain
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cd whatsapp-bridge && npm install && cd ..

# copy and edit envs
cp .env.example .env
cp whatsapp-bridge/.env.example whatsapp-bridge/.env

# run (process manager recommended)
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
cd whatsapp-bridge && node index.js &
```
For production, wrap both in systemd or PM2, put Nginx/Traefik in front, and enable TLS.

## Hardening Checklist
- Enforce auth on bridge endpoints (`BRIDGE_API_TOKEN`); never expose the bridge publicly.
- Terminate TLS; restrict ingress/egress with firewalls/security groups.
- Rotate OpenAI/Notion/bridge tokens regularly; keep them out of logs.
- Persist `.wwebjs_auth` securely; back up only if storage is trusted.
- Monitor `/health`, `/status/scheduler`, and bridge `/status`; alert on failures.
- Understand whatsapp-web.js fragility; have a plan for breakages or switch to official APIs for commercial use.
