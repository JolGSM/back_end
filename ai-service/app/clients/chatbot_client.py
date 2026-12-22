import logging

import httpx
from app.core.config import settings
from app.core.exceptions import ChatbotUnavailable

logger = logging.getLogger(__name__)

BOT_SLUG = "jolgsm"


async def request_chat(message: str, history: list[dict]) -> str:
    """ai_dp 사용법 챗봇 서버 호출. 문서 검색 봇이라 사용자 토큰·식별자는 넘기지 않는다."""
    if not settings.chatbot_url:
        raise ChatbotUnavailable()
    try:
        async with httpx.AsyncClient(timeout=50.0) as client:  # gateway 의 60초보다 먼저 끊는다
            response = await client.post(
                f"{settings.chatbot_url.rstrip('/')}/obot/bots/{BOT_SLUG}/chat",
                json={"message": message, "history": history},
            )
            response.raise_for_status()
            answer = response.json()["answer"]
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        logger.warning("chatbot request failed: %s", e)
        raise ChatbotUnavailable()
    if not isinstance(answer, str) or not answer.strip():
        logger.warning("chatbot returned no answer")
        raise ChatbotUnavailable()
    return answer
