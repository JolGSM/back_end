import httpx
from app.core.config import settings
from app.core.exceptions import AiNotConfigured, AiServiceUnavailable


async def request_generate(feedback_type: str, context: dict, access_token: str) -> dict:
    if not settings.ai_server_url:
        raise AiServiceUnavailable("LLM 서버가 설정되지 않았습니다")
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.ai_server_url}/llm/generate",
                json={"feedback_type": feedback_type, "context": context},
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            content = response.json()["data"]["content"]
    except httpx.TimeoutException:
        raise AiServiceUnavailable("LLM 응답 타임아웃 (30초)")
    except httpx.HTTPStatusError as e:
        try:
            code = e.response.json().get("error", {}).get("code", "")
        except (ValueError, AttributeError):
            code = ""
        if code == "AI_NOT_CONFIGURED":
            raise AiNotConfigured()
        raise AiServiceUnavailable("LLM 서버 연결 실패")
    except (httpx.RequestError, ValueError, KeyError, TypeError):
        # 연결 실패 또는 응답 형식 오류
        raise AiServiceUnavailable("LLM 서버 연결 실패")
    if not isinstance(content, dict):
        raise AiServiceUnavailable("LLM 응답 형식 오류")
    return content
