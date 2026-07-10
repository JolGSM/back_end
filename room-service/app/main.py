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
    # 재시작 시 모든 WS 연결이 끊기므로 participant_count를 0으로 초기화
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
