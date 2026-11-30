import asyncio
import os
import sys

# The async Postgres driver needs the selector event loop on Windows (app/main.py sets it too,
# but not every test imports app.main).
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Tests must never depend on (or leak) real secrets: set safe values before the app is imported.
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-0123456789"
os.environ.setdefault("ENCRYPTION_KEY", "7Kq3r8n7m0Wl3y3g0bq0pHq1o2Q7w3e6r5t4y3u2i1o=")
os.environ["PAYSTACK_SECRET_KEY"] = "sk_test_forr_dummy"

# Database tests (tests/integration) run only when TEST_DATABASE_URL points at an empty,
# throwaway Postgres database. They are skipped otherwise. Never point this at real data.
if os.environ.get("TEST_DATABASE_URL"):
    os.environ["DATABASE_URL"] = os.environ["TEST_DATABASE_URL"]
