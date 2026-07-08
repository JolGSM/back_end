from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    auth_service_url: str = "http://auth-service:8001"
    calendar_service_url: str = "http://calendar-service:8002"
    session_service_url: str = "http://session-service:8003"
    execution_service_url: str = "http://execution-service:8004"
    dashboard_service_url: str = "http://dashboard-service:8005"
    block_service_url: str = "http://block-service:8006"
    room_service_url: str = "http://room-service:8007"
    school_service_url: str = "http://school-service:8008"
    ai_service_url: str = "http://ai-service:8010"
    user_service_url: str = "http://user-service:8009"

    class Config:
        env_file = ".env"

settings = Settings()
