from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    ai_service_url: str = "http://ai-service:8010"
    rabbitmq_url: str | None = None

    class Config:
        env_file = ".env"

settings = Settings()
