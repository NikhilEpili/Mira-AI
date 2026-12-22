import base64
import hashlib
import os

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.db_url import normalize_async_database_url

INSECURE_SECRET_KEYS = frozenset(
    {
        "",
        "change-me-in-production",
        "changeme",
        "secret",
        "dev",
    }
)
MIN_SECRET_LENGTH = 32
KEY_BYTES = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MIRA API"
    environment: str = "development"
    debug: bool = False
    database_url: str = "sqlite+aiosqlite:///./mira.db"
    secret_key: str = "local-dev-only-secret-key-min-32-chars"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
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
    chat_encryption_key: str | None = None
    chat_rate_limit_per_minute: int = 20
    auth_rate_limit_per_minute: int = 12
    trust_proxy_headers: bool = False
    cookie_secure: bool | None = None
    allow_trainer_registration: bool | None = None

    @property
    def is_production(self) -> bool:
        if self.environment.lower() == "production":
            return True
        return bool(os.environ.get("RENDER") or os.environ.get("RENDER_SERVICE_ID"))

    @property
    def cookies_secure(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

    @property
    def cookie_samesite(self) -> str:
        return "none" if self.cookies_secure else "lax"

    @property
    def resolved_chat_encryption_key(self) -> str:
        if self.chat_encryption_key:
            return normalize_key_material(self.chat_encryption_key)
        if self.is_production:
            raise RuntimeError("CHAT_ENCRYPTION_KEY is required in production")
        return normalize_key_material(f"local-dev-chat-kek:{self.secret_key}")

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
    def trainer_registration_open(self) -> bool:
        if self.allow_trainer_registration is not None:
            return self.allow_trainer_registration
        return not self.is_production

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


def normalize_key_material(raw: str) -> str:
    candidate = raw.strip()
    if not candidate:
        raise RuntimeError("encryption key material is empty")
    padded = candidate + "=" * (-len(candidate) % 4)
    try:
        decoded = base64.urlsafe_b64decode(padded.encode("ascii"))
        if len(decoded) == KEY_BYTES:
            return base64.urlsafe_b64encode(decoded).decode("ascii").rstrip("=")
    except Exception:
        pass
    if len(candidate) < MIN_SECRET_LENGTH:
        raise RuntimeError("encryption key material must be at least 32 characters")
    digest = hashlib.sha256(candidate.encode("utf-8")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def validate_runtime_settings(cfg: Settings) -> None:
    if cfg.secret_key in INSECURE_SECRET_KEYS or len(cfg.secret_key) < MIN_SECRET_LENGTH:
        if cfg.is_production:
            raise RuntimeError("SECRET_KEY must be a unique value of at least 32 characters")
    if cfg.is_production:
        if cfg.seed_demo_data:
            raise RuntimeError("SEED_DEMO_DATA must be false in production")
        if not cfg.chat_encryption_key:
            raise RuntimeError("CHAT_ENCRYPTION_KEY is required in production")
        cfg.resolved_chat_encryption_key
        if any(origin.startswith("http://localhost") for origin in cfg.cors_origin_list):
            raise RuntimeError("CORS_ORIGINS must not include localhost in production")


settings = Settings()
