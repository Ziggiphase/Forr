from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings

# Values that must never be used as a real signing secret.
_PLACEHOLDER_SECRETS = {"", "change-me-in-production", "changeme", "secret"}

# The one .env file for the whole project lives at the repository root.
# Found from this file's location, so it loads the same way whatever folder you start the server in.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    """Every setting the backend reads. Real environment variables override the .env file."""

    DATABASE_URL: str = "postgresql+psycopg://forr:forr_dev@localhost:5432/forr_db"
    # Signs login and email-verification tokens. Required: there is deliberately no default.
    SECRET_KEY: str
    # Encrypts channel credentials stored in the database (Fernet key). Required: a random
    # fallback would make every stored token unreadable after a restart.
    ENCRYPTION_KEY: str
    DEBUG: bool = True
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    EMAIL_VERIFY_EXPIRE_HOURS: int = 24
    # Public HTTPS address of this backend as Twilio sees it (e.g. your ngrok domain).
    # Used to check Twilio webhook signatures. If unset, the address is rebuilt from
    # the request's forwarded headers.
    PUBLIC_BASE_URL: str | None = None
    # Where links in emails should point.
    FRONTEND_URL: str = "http://localhost:3000"

    # Third-party services. Missing keys switch the feature off or into mock mode.
    GROQ_API_KEY: str | None = None
    PAYSTACK_SECRET_KEY: str | None = None
    PAYSTACK_PUBLIC_KEY: str | None = None
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None
    # Where contact-form messages go. Falls back to SMTP_USER.
    CONTACT_EMAIL: str | None = None

    # Keys that are in .env files but no longer read (each business stores its own
    # encrypted Telegram/Twilio credentials) are ignored rather than rejected.
    model_config = {"env_file": ENV_FILE, "env_file_encoding": "utf-8", "extra": "ignore"}

    @field_validator("SECRET_KEY")
    @classmethod
    def secret_key_must_be_real(cls, value: str) -> str:
        if value.strip().lower() in _PLACEHOLDER_SECRETS or len(value) < 32:
            raise ValueError(
                "SECRET_KEY is missing or a placeholder. Generate one with "
                "`python -c \"import secrets; print(secrets.token_hex(32))\"` and put it in .env"
            )
        return value


settings = Settings()
