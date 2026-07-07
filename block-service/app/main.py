from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.routers.block_rules import router as block_rules_router
from app.db.base import Base
from app.db.session import engine
from app.models.block_rule import BlockRule  # noqa: F401 (Base.metadata에 등록시키기 위해 import 필요)

app = FastAPI(title="JolGSM Block Service")

@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)

@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {"code": exc.code, "message": exc.message}
        }
    )

app.include_router(block_rules_router)
