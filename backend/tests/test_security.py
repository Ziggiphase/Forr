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
