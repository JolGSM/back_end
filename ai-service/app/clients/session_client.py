import httpx
from app.core.config import settings
from app.core.exceptions import AiServiceUnavailable, CvForbidden, CvSessionNotFound


async def get_sessions(token: str) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.session_service_url}/sessions",
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json().get("data", [])
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise AiServiceUnavailable("session-service 연결 실패")


async def get_session(session_id: int, token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.session_service_url}/sessions/{session_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            if response.status_code == 403:
                raise CvForbidden()
            if response.status_code == 404:
                raise CvSessionNotFound()
            response.raise_for_status()
            return response.json().get("data", {})
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise AiServiceUnavailable("session-service 연결 실패")
