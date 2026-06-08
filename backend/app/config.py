from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- Core ---
    app_name: str = "dev-gpt"
    cors_origins: str = "http://localhost:3000"
    repos_dir: str = "/data/repos"

    # --- OpenAI ---
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = ""  # optional override (e.g. Azure / proxy)

    # --- Integrations toggle ---
    # When true, all enterprise integrations return realistic sample data.
    use_mocks: bool = True

    # --- Confluence ---
    confluence_base_url: str = ""
    confluence_email: str = ""
    confluence_api_token: str = ""

    # --- Splunk ---
    splunk_base_url: str = ""
    splunk_token: str = ""
    splunk_default_index: str = "main"

    # --- Dynatrace ---
    dynatrace_base_url: str = ""
    dynatrace_api_token: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def repos_path(self) -> Path:
        path = Path(self.repos_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


@lru_cache
def get_settings() -> Settings:
    return Settings()
