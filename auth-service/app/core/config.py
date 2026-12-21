from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str
    jwt_secret_key: str
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7
    datagsm_client_id: str
    datagsm_client_secret: str
    datagsm_redirect_uri: str
    datagsm_oauth_base_url: str = "https://oauth.authorization.datagsm.kr"
    datagsm_resource_base_url: str = "https://oauth.resource.datagsm.kr"

    @field_validator("jwt_secret_key")
    @classmethod
    def _strong_secret(cls, v: str) -> str:
        if len(v) < 16 or v == "your-secret-key-here":
            raise ValueError("JWT_SECRET_KEY must be a real secret of at least 16 chars")
        return v


settings = Settings()
