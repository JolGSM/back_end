from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret_key: str
    livekit_url: str | None = None  # wss://<project>.livekit.cloud
    livekit_api_key: str | None = None
    livekit_api_secret: str | None = None
    user_service_url: str = "http://user-service:8009"

settings = Settings()
