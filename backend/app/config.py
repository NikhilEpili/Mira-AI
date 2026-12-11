from pydantic_settings import BaseSettings, SettingsConfigDict

from app.db_url import normalize_async_database_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MIRA API"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./mira.db"
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60 * 24 * 7
    cors_origins: str = "http://localhost:3000"
    ai_provider: str = "openai"
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    ollama_base_url: str = "http://127.0.0.1:11434/v1"
    ollama_model: str = "llama3.2"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.0-flash"
    seed_demo_data: bool = False

    @property
    def async_database_url(self) -> str:
        return normalize_async_database_url(self.database_url)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def chat_completions_base_url(self) -> str:
        if self.ai_provider.lower() == "ollama":
            return self.ollama_base_url
        return self.openai_base_url

    @property
    def chat_completions_model(self) -> str:
        if self.ai_provider.lower() == "ollama":
            return self.ollama_model
        if (
            "groq.com" in self.openai_base_url
            and self.openai_model in ("gpt-4o-mini", "llama-3.3-70b-versatile")
        ):
            return "openai/gpt-oss-20b"
        return self.openai_model

    @property
    def chat_completions_api_key(self) -> str:
        if self.ai_provider.lower() == "ollama":
            return self.openai_api_key or "ollama"
        return self.openai_api_key or ""

    @property
    def llm_timeout_seconds(self) -> float:
        return 120.0 if self.ai_provider.lower() == "ollama" else 45.0

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def has_openai_compatible(self) -> bool:
        key = self.openai_api_key or ""
        return bool(key) and key != "ollama"

    @property
    def llm_configured(self) -> bool:
        provider = self.ai_provider.lower()
        if provider == "ollama":
            return True
        return self.has_gemini or self.has_openai_compatible


settings = Settings()