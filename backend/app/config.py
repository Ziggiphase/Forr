from pydantic import field_validator
from pydantic_settings import BaseSettings

# Values that must never be used as a real signing secret.
_PLACEHOLDER_SECRETS = {"", "change-me-in-production", "changeme", "secret"}


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    DATABASE_URL: str = "postgresql+psycopg://forr:forr_dev@localhost:5432/forr_db"
    # Signs login and email-verification tokens. Required: there is deliberately no default.
    SECRET_KEY: str
    DEBUG: bool = True
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    EMAIL_VERIFY_EXPIRE_HOURS: int = 24
    # Public HTTPS address of this backend as Twilio sees it (e.g. your ngrok domain).
    # Used to check Twilio webhook signatures. If unset, the address is rebuilt from
    # the request's forwarded headers.
    PUBLIC_BASE_URL: str | None = None
    # Where links in emails should point.
    FRONTEND_URL: str = "http://localhost:3000"

    model_config = {"env_file": "../.env", "env_file_encoding": "utf-8"}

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
