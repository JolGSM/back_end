import httpx
from app.core.config import settings
from app.core.exceptions import AiServiceUnavailable


async def generate(feedback_type: str, context: dict, token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.ai_server_url}/llm/generate",
                json={"feedback_type": feedback_type, "context": context},
                headers={"Authorization": f"Bearer {token}"},
            )
            response.raise_for_status()
            return response.json()["data"]["content"]
    except httpx.TimeoutException:
        raise AiServiceUnavailable("LLM 응답 타임아웃 (30초)")
    except (httpx.HTTPStatusError, httpx.RequestError):
        raise AiServiceUnavailable("llm-server 연결 실패")
