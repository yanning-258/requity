import pytest

from requity.settings import Settings


def test_settings_use_defaults() -> None:
    settings = Settings(_env_file=None)

    assert settings.app_name == "requity"
    assert settings.log_level == "INFO"


def test_settings_reads_environment_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")

    settings = Settings(_env_file=None)

    assert settings.log_level == "DEBUG"
