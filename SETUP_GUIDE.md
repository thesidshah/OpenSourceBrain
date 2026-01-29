# Setup Guide (OpenSourceBrain)

End-to-end steps to run the project locally.

## Prerequisites
- Python 3.11+
- Node.js 18+
- Git
- WhatsApp account (personal) for whatsapp-web.js
- Notion account + access to create 4 databases
- OpenAI account with an API key

## 1) Collect Keys and IDs
- **OpenAI API key:** https://platform.openai.com/api-keys
- **Notion integration:** https://notion.so/my-integrations → create one, copy token.
- **Notion DB IDs:** Create four databases (People, Projects, Ideas, Inbox Log) with schemas below, then copy each DB ID from the URL.

### Notion Schemas
**People**  
Name (Title), Contact (Text), Follow Ups (Rich Text), Last Spoke (Date)

**Projects**  
Name (Title), Status (Select: active, waiting, blocked, someday, done), Action (Text), Notes (Rich Text)

**Ideas**  
Title (Title), One Liner (Text), Elaboration (Rich Text)

**Inbox Log**  
Input (Title), Category (Select: people, project, idea), Confidence (Number), Status (Select: captured, needs_review, corrected, error), Stored To (Relation), User (Rich Text)

## 2) Clone and Configure
```bash
git clone <repo-url> OpenSourceBrain
cd OpenSourceBrain

cp .env.example .env
cp whatsapp-bridge/.env.example whatsapp-bridge/.env
```
Edit `.env` and `whatsapp-bridge/.env` with your keys, DB IDs, tokens, and numbers.

## 3) Install Dependencies
```bash
# Python
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# Node (bridge)
cd whatsapp-bridge && npm install && cd ..
```

## 4) Run Locally
Open two terminals:

**Terminal 1 – API**
```bash
cd OpenSourceBrain
source venv/bin/activate
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 – Bridge**
```bash
cd OpenSourceBrain/whatsapp-bridge
node index.js    # scan the QR code on first run
```

## 5) Verify
```bash
curl http://localhost:8000/health
curl http://localhost:3001/status
```
Send a WhatsApp message to your number and confirm a classified reply.

## 6) Common Customization
- Adjust `CONFIDENCE_THRESHOLD` in `.env` (higher = stricter).
- Change summary times: `DAILY_SUMMARY_TIME`, `WEEKLY_SUMMARY_DAY`, `WEEKLY_SUMMARY_TIME`.
- Restrict inbound senders on the bridge: set `ALLOWED_WHATSAPP_NUMBER` in `whatsapp-bridge/.env`.

## 7) Logs & Troubleshooting
- API logs: `logs/combined.log`, `logs/error.log`
- Bridge status: `http://localhost:3001/status`
- Typical fixes: verify env vars, ensure both processes run, confirm Notion field names (case-sensitive), and rescan QR if the session expires.

## Next Steps
- Ready for production? See `DEPLOYMENT.md` and `SECURITY.md`.
- Contributing? Check `CONTRIBUTING.md`.
