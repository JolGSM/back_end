from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.db.base import Base
from app.db.session import engine
from app.models.user import User  # noqa: F401
from app.models.friend_request import FriendRequest  # noqa: F401
from app.models.friendship import Friendship  # noqa: F401
from app.routers.users import router as users_router
from app.routers.friends import router as friends_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="JolGSM User Service", lifespan=lifespan)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": {"code": exc.code, "message": exc.message}},
    )


app.include_router(users_router)
app.include_router(friends_router)


# --- 공통 오류 응답(프론트가 {success,error} 로만 파싱할 수 있게) 및 헬스체크 ---
import logging as _logging
from fastapi.exceptions import RequestValidationError as _ValidationError
from fastapi.responses import JSONResponse as _JSONResponse
from starlette.exceptions import HTTPException as _HTTPException

_logger = _logging.getLogger(__name__)


def _error_response(status: int, code: str, message: str, headers: dict | None = None):
    return _JSONResponse(
        status_code=status,
        content={"success": False, "error": {"code": code, "message": message}},
        headers=headers,
    )


@app.exception_handler(_ValidationError)
def handle_validation_error(request, exc):
    return _error_response(422, "VALIDATION_ERROR", "요청 값이 올바르지 않습니다.")


@app.exception_handler(_HTTPException)
def handle_http_exception(request, exc):
    message = exc.detail if isinstance(exc.detail, str) else "요청을 처리할 수 없습니다."
    return _error_response(exc.status_code, f"HTTP_{exc.status_code}", message, exc.headers)


@app.exception_handler(Exception)
def handle_unexpected_error(request, exc):
    _logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return _error_response(500, "INTERNAL_ERROR", "서버 오류가 발생했습니다.")


@app.get("/healthz", include_in_schema=False)
def healthz():
    return {"status": "ok"}
