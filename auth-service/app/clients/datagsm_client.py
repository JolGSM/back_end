import httpx
from app.core.config import settings
from app.core.exceptions import AuthOAuthFailed


async def exchange_code(code: str, code_verifier: str) -> str:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.datagsm_oauth_base_url}/v1/oauth/token",
                json={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": settings.datagsm_redirect_uri,
                    "client_id": settings.datagsm_client_id,
                    "client_secret": settings.datagsm_client_secret,
                    "code_verifier": code_verifier,
                },
            )
            response.raise_for_status()
            return response.json()["access_token"]
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise AuthOAuthFailed()


async def get_userinfo(access_token: str) -> dict:
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{settings.datagsm_resource_base_url}/userinfo",
                headers={"Authorization": f"Bearer {access_token}"},
            )
            response.raise_for_status()
            return response.json()
    except (httpx.HTTPStatusError, httpx.TimeoutException, httpx.RequestError):
        raise AuthOAuthFailed()
