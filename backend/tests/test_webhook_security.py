import hashlib
import hmac

from starlette.requests import Request

from app.core.webhook_security import (
    compute_twilio_signature,
    public_request_url,
    verify_paystack_signature,
    verify_twilio_signature,
)

TWILIO_URL = "https://forr-dev.ngrok-free.app/api/v1/webhooks/twilio/whatsapp/abc"
TWILIO_PARAMS = {
    "From": "whatsapp:+2348012345678",
    "Body": "How much is the red bag?",
    "MessageSid": "SM123",
    "ProfileName": "Ada",
}
# Generated with Twilio's own RequestValidator("12345").compute_signature(TWILIO_URL, TWILIO_PARAMS)
TWILIO_SIGNATURE = "AembsOI+vkI4PT5ryvU3p7iKMBA="


def test_paystack_signature_accepts_genuine_request():
    body = b'{"event":"charge.success"}'
    sig = hmac.new(b"sk_test_abc", body, hashlib.sha512).hexdigest()
    assert verify_paystack_signature(body, sig, "sk_test_abc")


def test_paystack_signature_rejects_forgery_and_tampering():
    body = b'{"event":"charge.success"}'
    sig = hmac.new(b"sk_test_abc", body, hashlib.sha512).hexdigest()
    assert not verify_paystack_signature(body, None, "sk_test_abc")
    assert not verify_paystack_signature(body, "deadbeef", "sk_test_abc")
    assert not verify_paystack_signature(body + b" ", sig, "sk_test_abc")
    assert not verify_paystack_signature(body, sig, "sk_test_other")
    assert not verify_paystack_signature(body, sig, None)


def test_twilio_signature_matches_twilios_own_library():
    assert compute_twilio_signature(TWILIO_URL, TWILIO_PARAMS, "12345") == TWILIO_SIGNATURE
    assert verify_twilio_signature(TWILIO_URL, TWILIO_PARAMS, TWILIO_SIGNATURE, "12345")


def test_twilio_signature_rejects_changes():
    assert not verify_twilio_signature(TWILIO_URL, {**TWILIO_PARAMS, "Body": "free stuff"}, TWILIO_SIGNATURE, "12345")
    assert not verify_twilio_signature(TWILIO_URL.replace("https", "http"), TWILIO_PARAMS, TWILIO_SIGNATURE, "12345")
    assert not verify_twilio_signature(TWILIO_URL, TWILIO_PARAMS, None, "12345")
    assert not verify_twilio_signature(TWILIO_URL, TWILIO_PARAMS, TWILIO_SIGNATURE, None)


def _request(headers: dict, path="/api/v1/webhooks/twilio/whatsapp/abc", query=b""):
    scope = {
        "type": "http",
        "method": "POST",
        "scheme": "http",
        "server": ("localhost", 8000),
        "path": path,
        "query_string": query,
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
    }
    return Request(scope)


def test_public_url_prefers_configured_base_url():
    req = _request({"host": "localhost:8000"})
    assert public_request_url(req, "https://forr-dev.ngrok-free.app/") == TWILIO_URL


def test_public_url_rebuilt_from_proxy_headers():
    req = _request({"host": "forr-dev.ngrok-free.app", "x-forwarded-proto": "https"})
    assert public_request_url(req, None) == TWILIO_URL


def test_public_url_keeps_query_string():
    req = _request({"host": "localhost:8000"}, query=b"a=1")
    assert public_request_url(req, "https://x.example").endswith("/abc?a=1")
