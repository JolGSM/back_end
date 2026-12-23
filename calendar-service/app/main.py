from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.db.base import Base
from app.db.session import engine
from app.models.calendar_event import CalendarEvent  # noqa: F401
from app.routers.calendar import router as calendar_router


def _add_missing_columns() -> None:
    """create_all은 이미 있는 테이블에 새 컬럼을 추가하지 않으므로, 배포 때 빠진 컬럼만 직접 추가한다."""
    from sqlalchemy import inspect, text
    existing = {c["name"] for c in inspect(engine).get_columns("calendar_events")}
    ddl = {
        "goal_minutes": "ALTER TABLE calendar_events ADD COLUMN goal_minutes INTEGER NULL",
        "priority": "ALTER TABLE calendar_events ADD COLUMN priority VARCHAR(10) NOT NULL DEFAULT '보통'",
        "completed": "ALTER TABLE calendar_events ADD COLUMN completed BOOLEAN NOT NULL DEFAULT 0",
    }
    with engine.begin() as conn:
        for name, stmt in ddl.items():
            if name not in existing:
                conn.execute(text(stmt))


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _add_missing_columns()
    yield


app = FastAPI(title="JolGSM Calendar Service", lifespan=lifespan)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {"code": exc.code, "message": exc.message}
        }
    )


app.include_router(calendar_router)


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
