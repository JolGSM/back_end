from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    video_api_key: str | None = None
    video_api_url: str = "https://api.daily.co/v1"

    class Config:
        env_file = ".env"

settings = Settings()
