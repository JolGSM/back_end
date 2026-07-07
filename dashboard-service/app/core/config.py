from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    jwt_secret_key: str
    session_service_url: str = "http://session-service:8003"
    execution_service_url: str = "http://execution-service:8004"
    ai_service_url: str = "http://ai-service:8010"

    class Config:
        env_file = ".env"

settings = Settings()
