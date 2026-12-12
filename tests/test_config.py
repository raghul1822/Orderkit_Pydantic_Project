import pytest
from pydantic import ValidationError

from orderkit.config import Settings


def test_settings_read_orderkit_prefixed_env_vars(monkeypatch):
    monkeypatch.setenv("ORDERKIT_DEBUG", "yes")
    monkeypatch.setenv("ORDERKIT_LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("ORDERKIT_REQUEST_TIMEOUT", "45")

    settings = Settings(_env_file=None)

    assert settings.debug is True
    assert settings.log_level == "DEBUG"
    assert settings.request_timeout == 45


def test_defaults_apply_when_env_is_empty(monkeypatch):
    for name in ("ORDERKIT_DEBUG", "ORDERKIT_LOG_LEVEL", "ORDERKIT_REQUEST_TIMEOUT"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=None)

    assert settings.debug is False
    assert settings.log_level == "INFO"
    assert settings.openai_api_key is None


def test_api_key_is_hidden_when_printed(monkeypatch):
    monkeypatch.setenv("ORDERKIT_OPENAI_API_KEY", "sk-test-secret")

    settings = Settings(_env_file=None)

    assert "sk-test-secret" not in str(settings.openai_api_key)
    assert "sk-test-secret" not in repr(settings)
    assert settings.openai_api_key.get_secret_value() == "sk-test-secret"


def test_invalid_log_level_fails_at_startup(monkeypatch):
    monkeypatch.setenv("ORDERKIT_LOG_LEVEL", "VERBOSE")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_timeout_out_of_range_fails(monkeypatch):
    monkeypatch.setenv("ORDERKIT_REQUEST_TIMEOUT", "0")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)
