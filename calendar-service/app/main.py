from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.routers.calendar import router as calendar_router

app = FastAPI(title="JolGSM Calendar Service")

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
