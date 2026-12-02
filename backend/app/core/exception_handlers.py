import logging

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import (
    AppException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnauthorizedException,
    ValidationException,
)

logger = logging.getLogger(__name__)

INTERNAL_ERROR_MESSAGE = "Ocurrió un error interno al procesar la solicitud."


async def app_exception_handler(
    request: Request,
    exc: AppException,
):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": exc.message,
        },
    )


async def not_found_exception_handler(
    request: Request,
    exc: NotFoundException,
):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "message": exc.message,
        },
    )


async def conflict_exception_handler(
    request: Request,
    exc: ConflictException,
):
    return JSONResponse(
        status_code=409,
        content={
            "success": False,
            "message": exc.message,
        },
    )


async def validation_exception_handler(
    request: Request,
    exc: ValidationException,
):
    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": exc.message,
        },
    )

async def unauthorized_exception_handler(
    request: Request,
    exc: UnauthorizedException,
):
    return JSONResponse(
        status_code=401,
        content={
            "success": False,
            "message": exc.message,
        },
    )

async def forbidden_exception_handler(
    request: Request,
    exc: ForbiddenException,
):
    return JSONResponse(
        status_code=403,
        content={
            "success": False,
            "message": exc.message,
        },
    )


async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    """Errores de validación de Pydantic (422) con el mismo formato que el resto de la API."""

    errors = [
        {
            "campo": ".".join(str(part) for part in error["loc"] if part != "body"),
            "mensaje": error["msg"],
        }
        for error in exc.errors()
    ]

    first = errors[0] if errors else {"campo": "", "mensaje": "Datos inválidos."}

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "message": f"Dato inválido en '{first['campo']}': {first['mensaje']}",
            "errors": errors,
        },
    )


async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
):
    """Error de base de datos no previsto: 500 en JSON y sin detalles internos.

    El detalle (SQL, tablas, valores) solo va al log del servidor.
    """

    logger.exception("Error de base de datos no controlado en %s %s", request.method, request.url.path)

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": INTERNAL_ERROR_MESSAGE,
        },
    )


async def unhandled_exception_handler(
    request: Request,
    exc: Exception,
):
    """Cualquier otro error inesperado (cuando DEBUG=false): 500 en JSON."""

    logger.exception("Error no controlado en %s %s", request.method, request.url.path)

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "message": INTERNAL_ERROR_MESSAGE,
        },
    )
