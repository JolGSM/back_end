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
