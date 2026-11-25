"""Signature checks for incoming webhooks.

Webhook URLs are public, so anyone can POST to them. These checks prove a request
really came from Paystack or Twilio before we act on it.
"""
import base64
import hashlib
import hmac
from typing import Mapping, Optional

from starlette.requests import Request


def verify_paystack_signature(raw_body: bytes, signature: Optional[str], secret_key: Optional[str]) -> bool:
    """Paystack signs the raw request body with HMAC-SHA512 using your secret key
    and sends the hex digest in the `x-paystack-signature` header."""
    if not signature or not secret_key:
        return False
    expected = hmac.new(secret_key.encode(), raw_body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(expected, signature)


def compute_twilio_signature(url: str, params: Mapping[str, str], auth_token: str) -> str:
    """Twilio's algorithm: take the full URL, append every POST parameter as name+value
    sorted by name, HMAC-SHA1 it with the auth token, then base64-encode."""
    payload = url + "".join(f"{key}{params[key]}" for key in sorted(params))
    digest = hmac.new(auth_token.encode(), payload.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


def verify_twilio_signature(url: str, params: Mapping[str, str], signature: Optional[str], auth_token: Optional[str]) -> bool:
    if not signature or not auth_token:
        return False
    expected = compute_twilio_signature(url, params, auth_token)
    return hmac.compare_digest(expected, signature)


def public_request_url(request: Request, public_base_url: Optional[str]) -> str:
    """The URL Twilio actually called, which is what it signed.

    Behind ngrok (or any proxy) the app sees http://localhost..., but Twilio signed
    https://<your-domain>/.... Prefer PUBLIC_BASE_URL; otherwise rebuild it from the
    forwarded headers the proxy adds.
    """
    path_and_query = request.url.path
    if request.url.query:
        path_and_query += f"?{request.url.query}"

    if public_base_url:
        return public_base_url.rstrip("/") + path_and_query

    proto = request.headers.get("x-forwarded-proto", request.url.scheme).split(",")[0].strip()
    host = request.headers.get("x-forwarded-host") or request.headers.get("host") or request.url.netloc
    return f"{proto}://{host.split(',')[0].strip()}{path_and_query}"
