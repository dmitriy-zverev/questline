from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from questline import messages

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
    allow_origins: list[str] = ["http://localhost:5173"]

    app_title: str = messages.APP_TITLE
    app_description: str = messages.APP_DESCRIPTION

    database_url: str = "postgresql+asyncpg://questline:questline@localhost:5435/questline"

    jwt_secret: SecretStr = SecretStr(_DEV_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 30

    # Life-RPG rules that must not live in application code.
    reset_hour_msk: int = 4
    default_daily_target_xp: int = 100
    max_quest_templates: int = 50

    @field_validator("allow_origins", mode="before")
    @classmethod
    def origins_may_be_a_comma_list(cls, value: object) -> object:
        # pydantic-settings expects JSON for a list by default; an operator writing
        # ALLOW_ORIGINS=a,b should not have to discover that.
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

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
