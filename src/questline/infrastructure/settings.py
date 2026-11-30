from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_DEV_SECRET = "dev-only-secret-change-me-32-chars-min"


class Settings(BaseSettings):
    """Runtime configuration. Everything overridable from the environment."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = "postgresql+asyncpg://questline:questline@localhost:5435/questline"

    jwt_secret: SecretStr = SecretStr(_DEV_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30

    # Life-RPG rules that must not live in application code.
    reset_hour_msk: int = 4
    default_daily_target_xp: int = 100

    @field_validator("jwt_secret")
    @classmethod
    def secret_must_be_long(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return value

    @model_validator(mode="after")
    def refuse_default_secret_in_production(self) -> "Settings":
        # A public repo means the dev default is world-readable; issuing tokens
        # with it in production would let anyone forge them.
        if self.app_env == "production" and self.jwt_secret.get_secret_value() == _DEV_SECRET:
            raise ValueError("JWT_SECRET must be overridden when APP_ENV=production")
        return self


settings = Settings()
