from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret_key: str
    ai_service_url: str = "http://ai-service:8010"
    rabbitmq_url: str | None = None

settings = Settings()
