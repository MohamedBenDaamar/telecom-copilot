"""Uniform errors before SSE headers are sent. Never serialize user input or exceptions."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def register_errors(api: FastAPI) -> None:
    @api.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        fields = [list(e["loc"]) for e in exc.errors()]
        return JSONResponse({"code": 422, "detail": "Requête invalide.", "fields": fields}, 422)

    @api.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        detail = "Service indisponible." if exc.status_code >= 500 else exc.detail
        return JSONResponse(
            {"code": exc.status_code, "detail": detail}, exc.status_code, headers=exc.headers
        )

    @api.exception_handler(Exception)
    async def failure(request: Request, exc: Exception):
        return JSONResponse({"code": 500, "detail": "Service indisponible."}, 500)
