from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    jwt_secret_key: str
    session_service_url: str = "http://session-service:8003"
    execution_service_url: str = "http://execution-service:8004"
    ai_service_url: str = "http://ai-service:8010"

settings = Settings()
