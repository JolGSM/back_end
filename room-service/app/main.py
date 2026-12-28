from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session as DBSession
from app.core.exceptions import JolGsmException
from app.db.base import Base
from app.db.session import engine
from app.models.room import Room  # noqa: F401
from app.models.message import Message  # noqa: F401
from app.models.room_invite import RoomInvite  # noqa: F401
from app.routers.rooms import router as rooms_router
from app.routers.websocket import router as ws_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    # 재시작 시 모든 WS 연결이 끊기므로 participant_count만 0으로 초기화
    # (is_active는 건드리지 않음 — 예전에는 배포·재시작 때마다 모든 방이 비활성화되어 사라졌음)
    with DBSession(engine) as db:
        db.query(Room).update({"participant_count": 0})
        db.commit()
    yield


app = FastAPI(title="JolGSM Room Service", lifespan=lifespan)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {"code": exc.code, "message": exc.message}
        }
    )


app.include_router(rooms_router)
app.include_router(ws_router)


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
