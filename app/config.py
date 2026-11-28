from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    redis_url: str
    embeddings_url: str
    gemini_api_key: str
    gemini_model: str = "gemini-3.5-flash-lite"


settings = Settings()