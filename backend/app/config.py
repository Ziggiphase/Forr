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
    # Browser origins allowed to call the API, comma-separated. Defaults to FRONTEND_URL.
    CORS_ORIGINS: str | None = None
    # Run the message worker inside the web process (the free-hosting default). Set false
    # when running `python -m app.worker` as its own service.
    WORKER_IN_PROCESS: bool = True

    @property
    def cors_origins(self) -> list[str]:
        raw = self.CORS_ORIGINS or self.FRONTEND_URL
        return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]

    # Third-party services. Missing keys switch the feature off or into mock mode.
    GROQ_API_KEY: str | None = None
    PAYSTACK_SECRET_KEY: str | None = None
    PAYSTACK_PUBLIC_KEY: str | None = None
    # Email in production: Brevo's API over HTTPS (free hosts block SMTP). EMAIL_FROM must be a
    # sender verified in Brevo; it defaults to SMTP_USER.
    BREVO_API_KEY: str | None = None
    EMAIL_FROM: str | None = None
    EMAIL_FROM_NAME: str = "Forr"
    # Email on your own machine: Gmail SMTP with an app password.
    SMTP_USER: str | None = None
    SMTP_PASS: str | None = None
    # Where contact-form messages go. Falls back to SMTP_USER.
    CONTACT_EMAIL: str | None = None

    # The Forr Riders Telegram bot (services/rider_bot.py): one bot for every business's riders,
    # made with @BotFather. Without it, the Riders page has no invite link.
    RIDER_BOT_TOKEN: str | None = None

    # Monitoring (roadmap 13h, docs/monitoring.md). Without SENTRY_DSN errors only go to the logs.
    SENTRY_DSN: str | None = None
    SENTRY_ENVIRONMENT: str = "development"
    # Which deploy an error came from; Render sets RENDER_GIT_COMMIT on every deploy.
    RENDER_GIT_COMMIT: str | None = None
    LOG_LEVEL: str = "INFO"
    # JSON log lines (for the host's log search). Defaults to on when DEBUG is off.
    LOG_JSON_LINES: bool | None = None

    @property
    def LOG_JSON(self) -> bool:
        return self.LOG_JSON_LINES if self.LOG_JSON_LINES is not None else not self.DEBUG

    @property
    def SENTRY_RELEASE(self) -> str | None:
        return self.RENDER_GIT_COMMIT

    # Keys that are in .env files but no longer read (each business stores its own
    # encrypted Telegram/Twilio credentials) are ignored rather than rejected.
    model_config = {"env_file": ENV_FILE, "env_file_encoding": "utf-8", "extra": "ignore"}

    @field_validator("DATABASE_URL")
    @classmethod
    def use_the_psycopg_driver(cls, value: str) -> str:
        # Hosts like Neon hand out postgres:// or postgresql:// addresses; SQLAlchemy needs the driver named.
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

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
