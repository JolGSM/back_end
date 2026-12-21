import httpx
from fastapi import FastAPI, Request
from fastapi.responses import Response
from app.core.config import settings

app = FastAPI(
    title="JolGSM Gateway",
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

ROUTE_MAP = {
    "/auth": settings.auth_service_url,
    "/calendar": settings.calendar_service_url,
    "/sessions": settings.session_service_url,
    "/executions": settings.execution_service_url,
    "/dashboard": settings.dashboard_service_url,
    "/streaks": settings.dashboard_service_url,
    "/badges": settings.dashboard_service_url,
    "/block-rules": settings.block_service_url,
    "/rooms": settings.room_service_url,
    "/school": settings.school_service_url,
    "/ai": settings.ai_service_url,
    "/users": settings.user_service_url,
    "/friends": settings.user_service_url,
}

@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


def resolve_upstream(path: str) -> str | None:
    for prefix, url in ROUTE_MAP.items():
        if path.startswith(prefix):
            return url
    return None

@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy(request: Request, path: str):
    full_path = "/" + path
    upstream = resolve_upstream(full_path)
    if upstream is None:
        return Response(content="Not Found", status_code=404)

    url = upstream + full_path
    headers = dict(request.headers)
    headers.pop("host", None)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.request(
            method=request.method,
            url=url,
            headers=headers,
            content=await request.body(),
            params=request.query_params,
        )

    return Response(
        content=response.content,
        status_code=response.status_code,
        headers=dict(response.headers),
    )
