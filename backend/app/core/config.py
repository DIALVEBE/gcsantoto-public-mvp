"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings used by the backend.

    Attributes:
        app_name: Human readable application name used in OpenAPI metadata.
        api_prefix: Prefix applied to versioned API routes.
        database_url: SQLAlchemy compatible PostgreSQL connection URL.
        storage_path: Local folder used to store uploaded files.
        max_evidence_file_size_mb: Maximum accepted size per uploaded evidence
            file, in megabytes.
        jwt_secret_key: Secret key used to sign JWT access tokens.
        jwt_algorithm: JWT signing algorithm.
        jwt_access_token_expire_minutes: Access token lifetime in minutes.
        jwt_refresh_token_expire_days: Refresh token lifetime in days.
        cors_origins: Comma-separated browser origins allowed to call the API.
        smtp_host: SMTP server hostname used for transactional email.
        smtp_port: SMTP server port.
        smtp_user: SMTP account username.
        smtp_password: SMTP application password kept outside version control.
        smtp_from_email: Sender email shown in recovery messages.
        smtp_from_name: Sender display name shown in recovery messages.
        smtp_use_tls: Whether the SMTP connection must use STARTTLS.
        notification_test_recipient: Safe mailbox that receives notification
            test deliveries while production delivery is disabled.
        notification_production_enabled: Whether notification campaigns may
            deliver directly to real intended recipients.
        password_reset_delivery_override: Optional local-only mailbox that receives
            every recovery message while preserving the account being recovered.
        frontend_reset_password_url: Frontend URL opened from recovery messages.
        password_reset_token_expire_minutes: Recovery-link lifetime in minutes.
        password_reset_min_interval_seconds: Minimum delay between emails for one user.
    """

    app_name: str = "gcSantoto Backend"
    api_prefix: str = "/api/v1"
    database_url: str = Field(
        default="postgresql+psycopg://gcsantoto:gcsantoto_dev_password@localhost:5432/gcsantoto_public",
        validation_alias="DATABASE_URL",
    )
    storage_path: str = Field(default="backend/storage", validation_alias="STORAGE_PATH")
    max_evidence_file_size_mb: int = Field(default=25, validation_alias="MAX_EVIDENCE_FILE_SIZE_MB")
    jwt_secret_key: str = Field(
        default="dev-only-change-this-secret-before-production",
        validation_alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", validation_alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=60,
        validation_alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    jwt_refresh_token_expire_days: int = Field(
        default=7,
        validation_alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS",
    )
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        validation_alias="CORS_ORIGINS",
    )
    smtp_host: str = Field(default="", validation_alias="SMTP_HOST")
    smtp_port: int = Field(default=587, validation_alias="SMTP_PORT")
    smtp_user: str = Field(default="", validation_alias="SMTP_USER")
    smtp_password: SecretStr = Field(default=SecretStr(""), validation_alias="SMTP_PASSWORD")
    smtp_from_email: str = Field(default="", validation_alias="SMTP_FROM_EMAIL")
    smtp_from_name: str = Field(default="gcSantoto", validation_alias="SMTP_FROM_NAME")
    smtp_use_tls: bool = Field(default=True, validation_alias="SMTP_USE_TLS")
    notification_test_recipient: str = Field(
        default="",
        validation_alias="NOTIFICATION_TEST_RECIPIENT",
    )
    notification_production_enabled: bool = Field(
        default=False,
        validation_alias="NOTIFICATION_PRODUCTION_ENABLED",
    )
    password_reset_delivery_override: str = Field(
        default="",
        validation_alias="PASSWORD_RESET_DELIVERY_OVERRIDE",
    )
    frontend_reset_password_url: str = Field(
        default="http://127.0.0.1:5173/reset-password",
        validation_alias="FRONTEND_RESET_PASSWORD_URL",
    )
    password_reset_token_expire_minutes: int = Field(
        default=30,
        validation_alias="PASSWORD_RESET_TOKEN_EXPIRE_MINUTES",
    )
    password_reset_min_interval_seconds: int = Field(
        default=60,
        validation_alias="PASSWORD_RESET_MIN_INTERVAL_SECONDS",
    )

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings.

    Returns:
        Settings: The environment-backed settings instance.
    """

    return Settings()
