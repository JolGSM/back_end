from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    jwt_secret_key: str
    calendar_service_url: str = "http://calendar-service:8002"
    session_service_url: str = "http://session-service:8003"

    class Config:
        env_file = ".env"

settings = Settings()
