import pytest
from pydantic import ValidationError

from questline import strings
from questline.infrastructure.settings import Settings


def make_settings(**overrides: object) -> Settings:
    # _env_file=None isolates the test from a developer's local .env
    return Settings(_env_file=None, **overrides)  # pyright: ignore[reportCallIssue]


def test_production_refuses_the_dev_default_secret() -> None:
    with pytest.raises(ValidationError):
        make_settings(app_env="production", jwt_secret="dev-only-secret-change-me-32-chars-min")


def test_production_accepts_an_overridden_secret() -> None:
    settings = make_settings(
        app_env="production",
        jwt_secret="a-real-secret-that-is-long-enough-for-hs256",
    )
    assert settings.app_env == "production"


def test_allow_origins_accepts_a_comma_separated_list() -> None:
    settings = make_settings(allow_origins="http://localhost:5173, https://questline.dvzverev.ru")
    assert settings.allow_origins == ["http://localhost:5173", "https://questline.dvzverev.ru"]


def test_app_metadata_defaults_come_from_the_strings_module() -> None:
    settings = make_settings()
    assert settings.app_title == strings.APP_TITLE
    assert settings.app_description == strings.APP_DESCRIPTION


def test_app_metadata_is_overridable() -> None:
    settings = make_settings(app_title="Something else")
    assert settings.app_title == "Something else"


def test_short_secret_is_rejected() -> None:
    with pytest.raises(ValidationError):
        make_settings(jwt_secret="too-short")
