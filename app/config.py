from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Telegram
    bot_token: str
    admin_user_id: int | None = None

    # DB
    database_url: str = "sqlite:///data/goroscop.sqlite3"

    # OpenRouter (optional)
    openrouter_api_key: str | None = None
    openrouter_model: str = "openai/gpt-4.1-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_site_url: str | None = None
    openrouter_app_name: str | None = "goroscop-bot"

    # App behavior
    tz: str = "Europe/Moscow"
    default_tone: str = "absurd"

    # Feature flags
    enable_premium: bool = False


settings = Settings()

