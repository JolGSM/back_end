from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret_key: str
    livekit_url: str = ""
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    user_service_url: str = "http://user-service:8009"

settings = Settings()
