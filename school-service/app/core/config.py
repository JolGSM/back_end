from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    jwt_secret_key: str
    neis_api_key: str
    neis_atpt_ofcdc_sc_code: str = "F10"
    neis_sd_schul_code: str


settings = Settings()
