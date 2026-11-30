import uuid
from datetime import timedelta

import pytest
from pydantic import ValidationError

from app.config import Settings
from app.core.security import (
    TOKEN_TYPE_ACCESS,
    TOKEN_TYPE_EMAIL_VERIFY,
    create_access_token,
    create_email_verification_token,
    decode_email_verification_token,
    decode_token,
)


def test_access_token_round_trip():
    token = create_access_token("owner@example.com")
    assert decode_token(token, TOKEN_TYPE_ACCESS) == "owner@example.com"


def test_expired_access_token_is_rejected():
    token = create_access_token("owner@example.com", expires_delta=timedelta(seconds=-1))
    assert decode_token(token, TOKEN_TYPE_ACCESS) is None


def test_tampered_token_is_rejected():
    token = create_access_token("owner@example.com")
    assert decode_token(token[:-2] + "xx", TOKEN_TYPE_ACCESS) is None


def test_verification_token_round_trip():
    user_id = uuid.uuid4()
    assert decode_email_verification_token(create_email_verification_token(user_id)) == user_id


def test_raw_user_id_is_not_a_valid_verification_token():
    # The old scheme used the user's ID as the token; that must no longer work.
    assert decode_email_verification_token(str(uuid.uuid4())) is None


def test_tokens_cannot_be_used_for_the_wrong_purpose():
    verify_token = create_email_verification_token(uuid.uuid4())
    login_token = create_access_token("owner@example.com")
    assert decode_token(verify_token, TOKEN_TYPE_ACCESS) is None
    assert decode_token(login_token, TOKEN_TYPE_EMAIL_VERIFY) is None


@pytest.mark.parametrize("bad", ["change-me-in-production", "short", ""])
def test_placeholder_secret_key_is_refused(bad):
    with pytest.raises(ValidationError):
        Settings(SECRET_KEY=bad, _env_file=None)


# --- Password reset tokens -------------------------------------------------

from app.core.security import (  # noqa: E402
    create_password_reset_token,
    get_password_hash,
    read_password_reset_token,
    reset_token_matches,
)


def test_reset_token_round_trip():
    user_id = uuid.uuid4()
    old_hash = get_password_hash("old-password-1")
    claims = read_password_reset_token(create_password_reset_token(user_id, old_hash))
    assert claims is not None
    assert claims[0] == user_id
    assert reset_token_matches(claims[1], old_hash)


def test_reset_token_stops_working_after_password_changes():
    user_id = uuid.uuid4()
    old_hash = get_password_hash("old-password-1")
    _, fingerprint = read_password_reset_token(create_password_reset_token(user_id, old_hash))
    assert not reset_token_matches(fingerprint, get_password_hash("new-password-2"))


def test_other_tokens_are_not_reset_tokens():
    assert read_password_reset_token(create_access_token("owner@example.com")) is None
    assert read_password_reset_token(create_email_verification_token(uuid.uuid4())) is None
    assert read_password_reset_token("not-a-token") is None


# --- Agent knowledge text and WhatsApp numbers --------------------------------

from app.api.businesses import normalise_whatsapp_number  # noqa: E402
from app.services.agent import build_knowledge_text  # noqa: E402


def test_knowledge_text_includes_owner_answers_and_skips_blanks():
    text = build_knowledge_text({
        "delivery_fee": "  ",
        "business_hours": "9 to 5",
        "faqs": [{"question": "Do you gift wrap?", "answer": "Yes, free."}, {"question": "Empty answer", "answer": ""}],
    })
    assert "Delivery Fee/Policy: Not specified" in text
    assert "Business Hours: 9 to 5" in text
    assert "Q: Do you gift wrap?\nA: Yes, free." in text
    assert "Empty answer" not in text


def test_whatsapp_numbers_are_normalised():
    assert normalise_whatsapp_number("+1 415 523 8886") == "whatsapp:+14155238886"
    assert normalise_whatsapp_number("whatsapp:+14155238886") == "whatsapp:+14155238886"
    assert normalise_whatsapp_number("  ") is None
