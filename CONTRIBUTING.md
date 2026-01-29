# Contributing to OpenSourceBrain

Thanks for improving OpenSourceBrain! This guide keeps contributions fast and predictable.

## Ways to Help
- Bug fixes and hardening (API, bridge, Notion/OpenAI error paths)
- Documentation and examples
- Deployment/ops improvements
- Compatibility (Node/Python version bumps, whatsapp-web.js updates)

## Issues
- Search existing issues first.
- Include: environment (OS, Python/Node versions), steps to reproduce, expected vs actual, and logs (redact secrets).

## Pull Requests
1. Fork and branch from `main`: `git checkout -b feature/my-change`.
2. Keep changes focused and small; add tests or logging where behavior changes.
3. Update docs when behavior or configuration changes.
4. Run local checks (see below) before opening the PR.
5. Use clear commit messages and PR descriptions (what/why/how to test).

## Local Checks
```bash
# Python
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m compileall app            # quick syntax sanity

# FastAPI smoke (requires env vars)
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Node bridge
cd whatsapp-bridge && npm install
node index.js                       # requires QR + API running
```

If you add linting/formatting in a PR (e.g., ruff/black, eslint/prettier), document the commands in the PR.

## Style & Patterns
- Python: async I/O, type hints, Pydantic models, `loguru` logging, specific exception handling.
- Imports: stdlib → third-party → local (`app.*`).
- Services: singleton instances at module level (see `app/services`).
- Do not commit secrets or WhatsApp session files; `.env` and `.wwebjs_auth/` are gitignored.

## Security
- Do not share real tokens, phone numbers, or Notion IDs in issues/PRs.
- Report vulnerabilities privately (see `SECURITY.md`).

## License
By contributing, you agree that your contributions are licensed under the MIT License.
