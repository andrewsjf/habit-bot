from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    BOT_TOKEN: str
    DATABASE_URL: str = "sqlite+aiosqlite:///habits.db"
    REMINDER_HOUR: int = 9   # час утреннего напоминания (UTC)
    REMINDER_MINUTE: int = 0


settings = Settings()
