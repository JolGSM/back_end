import json
from app.core.config import settings
from app.core.exceptions import AiNotConfigured, AiServiceUnavailable, ValidationError
from app.agents.prompts import build_prompt


def _parse_json(text: str) -> dict:
    start = text.find("{")
    end = text.rfind("}") + 1
    if start == -1 or end == 0 or start >= end:
        raise AiServiceUnavailable("LLM이 유효한 JSON을 반환하지 않았습니다.")
    return json.loads(text[start:end])


async def generate(feedback_type: str, context: dict) -> dict:
    prompt = build_prompt(feedback_type, context)

    if settings.llm_provider == "anthropic":
        if not settings.anthropic_api_key:
            raise AiNotConfigured()
        try:
            from anthropic import AsyncAnthropic
            client = AsyncAnthropic(api_key=settings.anthropic_api_key)
            message = await client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=512,
                messages=[{"role": "user", "content": prompt}],
            )
            return _parse_json(message.content[0].text)
        except (AiNotConfigured, AiServiceUnavailable, ValidationError):
            raise
        except Exception as e:
            raise AiServiceUnavailable(str(e))

    if settings.llm_provider == "ollama":
        try:
            import httpx
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    f"{settings.ollama_base_url}/api/generate",
                    json={"model": settings.ollama_model, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                return _parse_json(resp.json()["response"])
        except (AiServiceUnavailable, ValidationError):
            raise
        except Exception as e:
            raise AiServiceUnavailable(str(e))

    raise AiServiceUnavailable(f"지원하지 않는 llm_provider: {settings.llm_provider}")
