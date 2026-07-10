from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    jwt_secret_key: str
    database_url: str
    ai_server_url: str = "http://llm-server:8011"
    calendar_service_url: str = "http://calendar-service:8002"
    session_service_url: str = "http://session-service:8003"
    execution_service_url: str = "http://execution-service:8004"


settings = Settings()
