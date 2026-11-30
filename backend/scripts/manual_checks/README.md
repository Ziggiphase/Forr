# Manual checks

One-off scripts written while building each phase. They call a **running** backend
(`http://localhost:8000`) or the dev database, and some use real API keys (Groq, Twilio).

A few also need packages that are not in `requirements.txt` (`twilio`, `reportlab`).

They are **not** part of the automated tests: `pytest` only collects `backend/tests/`.
Run one by hand from `backend/`, with the server up:

```powershell
venv\Scripts\python.exe scripts\manual_checks\check_auth.py
```

When a check matters enough to keep, rewrite it as a proper test in `backend/tests/`
(see `tests/integration/` for the database-backed pattern) and delete the script.
