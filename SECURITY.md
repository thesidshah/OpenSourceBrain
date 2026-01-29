# Security Policy

## Reporting a Vulnerability
- Please email the maintainer privately with details and a repro. If email is unavailable, open a minimal GitHub issue that asks for a secure contact channel (no exploit details).
- Include versions (commit SHA), environment, and a proof-of-concept when possible.
- Do not post secrets, live tokens, or phone numbers in issues.

## Scope
- FastAPI backend (`app/`)
- WhatsApp bridge (`whatsapp-bridge/`)
- Dockerfiles and deployment artifacts

## Expectations
- We will acknowledge reports within 7 days and aim to share a remediation plan or timeline shortly after.
- Please allow a reasonable disclosure window so fixes can be prepared and released.

## Hardening Tips (for operators)
- Keep `BRIDGE_API_TOKEN` and `WHATSAPP_BRIDGE_TOKEN` private; never expose the bridge without auth.
- Run behind TLS; restrict inbound traffic to the API and bridge.
- Persist `.wwebjs_auth` securely and back up only if you trust the storage.
- Rotate OpenAI/Notion/bridge tokens regularly and audit logs.
