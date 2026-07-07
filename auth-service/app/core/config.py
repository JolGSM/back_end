from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    jwt_secret_key: str
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7
    datagsm_client_id: str
    datagsm_client_secret: str
    datagsm_redirect_uri: str
    datagsm_oauth_base_url: str = "https://oauth.authorization.datagsm.kr"
    datagsm_resource_base_url: str = "https://oauth.resource.datagsm.kr"

    class Config:
        env_file = ".env"


settings = Settings()
