from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.routers.dashboard import router as dashboard_router
from app.routers.streaks import router as streaks_router
from app.routers.badges import router as badges_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="JolGSM Dashboard Service", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"success": False, "error": {"code": exc.code, "message": exc.message}},
    )


app.include_router(dashboard_router)
app.include_router(streaks_router)
app.include_router(badges_router)
