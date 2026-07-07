from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from app.core.exceptions import JolGsmException
from app.routers.dashboard import router as dashboard_router

app = FastAPI(title="JolGSM Dashboard Service")

@app.exception_handler(JolGsmException)
def handle_jolgsm_exception(request: Request, exc: JolGsmException):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {"code": exc.code, "message": exc.message}
        }
    )

app.include_router(dashboard_router)
