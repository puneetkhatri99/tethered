from pathlib import Path
import sys

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.exceptions import AppException
from app.core.responses import error_response
from app.features.auth.router import router as auth_router
from app.features.pairing.router import router as pairing_router
from app.features.wallpapers.router import router as wallpapers_router


def create_app() -> FastAPI:
    app = FastAPI(title="Tethered API", debug=True, version="0.1.0")

    @app.exception_handler(AppException)
    async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_response(
                message=exc.message,
                code=exc.code,
                details=jsonable_encoder(exc.details),
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_response(
                message="Validation error.",
                code="VALIDATION_ERROR",
                details=jsonable_encoder(exc.errors()),
            ),
        )

    @app.get("/")
    async def read_root() -> dict[str, str]:
        return {"message": "Tethered API"}
    
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(pairing_router, prefix="/api/v1")
    app.include_router(wallpapers_router, prefix="/api/v1")
    return app


app = create_app()
