from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    jwt_secret_key: str
    calendar_service_url: str = "http://calendar-service:8002"
    session_service_url: str = "http://session-service:8003"

settings = Settings()
