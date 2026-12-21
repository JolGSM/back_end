import httpx
from fastapi import FastAPI, Request
from fastapi.responses import Response
from app.core.config import settings

app = FastAPI(title="JolGSM Gateway")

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

HOP_BY_HOP = {"host", "connection", "keep-alive", "transfer-encoding", "te", "trailer", "upgrade",
              "proxy-authorization", "proxy-authenticate", "content-length"}
# httpx already decoded the body, so upstream encoding/length headers no longer match it
RESPONSE_STRIP = HOP_BY_HOP | {"content-encoding"}


def resolve_upstream(path: str) -> str | None:
    if ".." in path.split("/"):
        return None
    for prefix, url in ROUTE_MAP.items():
        if path == prefix or path.startswith(prefix + "/"):
            return url
    return None


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def proxy(request: Request, path: str):
    full_path = "/" + path
    upstream = resolve_upstream(full_path)
    if upstream is None:
        return Response(content="Not Found", status_code=404)

    # raw_path keeps %-escapes so an encoded "?" or "/" is not turned into query/path syntax
    raw_path = request.scope.get("raw_path", full_path.encode()).decode()
    if ".." in raw_path.lower().replace("%2e", ".").split("/"):
        return Response(content="Not Found", status_code=404)
    url = upstream + raw_path
    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_BY_HOP}

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=request.method,
                url=url,
                headers=headers,
                content=await request.body(),
                params=request.query_params,
            )
    except httpx.TimeoutException:
        return Response(content="Upstream timeout", status_code=504)
    except httpx.RequestError:
        return Response(content="Bad gateway", status_code=502)

    result = Response(content=response.content, status_code=response.status_code)
    for k, v in response.headers.multi_items():  # keep repeated headers (Set-Cookie)
        if k.lower() not in RESPONSE_STRIP:
            result.headers.append(k, v)
    return result
