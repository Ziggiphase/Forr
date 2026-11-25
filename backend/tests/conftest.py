import os

# Tests must never depend on (or leak) real secrets: set safe values before the app is imported.
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-0123456789"
os.environ.setdefault("ENCRYPTION_KEY", "7Kq3r8n7m0Wl3y3g0bq0pHq1o2Q7w3e6r5t4y3u2i1o=")
os.environ["PAYSTACK_SECRET_KEY"] = "sk_test_forr_dummy"
