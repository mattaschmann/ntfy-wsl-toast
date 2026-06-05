# Pydantic-settings config model. Secrets via env vars (NTFY_TOKEN, NTFY_PASSWORD).

from pathlib import Path
from typing import ClassVar

from pydantic import Field
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict


class NtfyConfig(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="NTFY_",
        json_file="config.json",
        json_file_encoding="utf-8",
        extra="ignore",
    )

    server: str = "https://ntfy.sh"
    topics: list[str] = Field(default_factory=list)
    username: str | None = None
    password: str | None = None
    token: str | None = None
    reconnect_delay: int = Field(default=5, alias="reconnect_delay_seconds")
    app_name: str = "ntfy"

    _json_file_override: ClassVar[Path | None] = None

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        from pydantic_settings import JsonConfigSettingsSource

        json_file = cls._json_file_override or cls.model_config.get("json_file", "config.json")
        return (
            init_settings,
            env_settings,
            JsonConfigSettingsSource(settings_cls, json_file=json_file),
        )


def load_config(config_path: Path | None = None) -> NtfyConfig:
    if config_path and config_path.exists():
        NtfyConfig._json_file_override = config_path
    else:
        NtfyConfig._json_file_override = None
    return NtfyConfig()
