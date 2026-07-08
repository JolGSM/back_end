from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret_key: str
    video_api_key: str | None = None
    video_api_url: str = "https://api.daily.co/v1"
    user_service_url: str = "http://user-service:8009"

settings = Settings()
