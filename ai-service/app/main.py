from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.db.base import Base
from app.db.session import engine
from app.models.cv_event import CvEvent  # noqa: F401
from app.models.llm_feedback import LlmFeedback  # noqa: F401
from app.routers.cv import router as cv_router
from app.routers.llm import router as llm_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="JolGSM AI Service", lifespan=lifespan)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": {"code": exc.code, "message": exc.message}},
    )


app.include_router(cv_router)
app.include_router(llm_router)
