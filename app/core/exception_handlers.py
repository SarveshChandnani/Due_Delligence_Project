
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app.core.exceptions import (
    ApplicationError,
    SessionNotFoundError,
    SessionAlreadyArchivedError,
    SessionNotArchivedError,
    IngestionError,
    NoFilesProvidedError,
    DocumentsNotReadyError,
    NoValidFilesError,
    TooManyFilesError,
    SessionArchivedError,
    IngestionJobNotFoundError,
    IngestionJobAlreadyRunningError,
    NoFilesProvidedError,
    FileTooLarge,
    ChatBusyError,
    ChatTimeoutError,
    ChatFailedError,
    ReportAlreadyRunningError,
    ReportNotFoundError,
    ReportNotReadyError
)

logger = logging.getLogger(__name__)


# Map application exceptions to HTTP status codes.
EXCEPTION_STATUS_MAP = {
    SessionNotFoundError: status.HTTP_404_NOT_FOUND,
    SessionAlreadyArchivedError: status.HTTP_409_CONFLICT,
    SessionNotArchivedError: status.HTTP_409_CONFLICT,
    NoFilesProvidedError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    TooManyFilesError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    NoValidFilesError: status.HTTP_422_UNPROCESSABLE_ENTITY,
    IngestionJobAlreadyRunningError: status.HTTP_409_CONFLICT,
    IngestionJobNotFoundError: status.HTTP_404_NOT_FOUND,
    SessionArchivedError: status.HTTP_409_CONFLICT,
    DocumentsNotReadyError: status.HTTP_409_CONFLICT,
    FileTooLarge: status.HTTP_400_BAD_REQUEST,
    ChatBusyError: status.HTTP_409_CONFLICT,
    ChatTimeoutError: status.HTTP_504_GATEWAY_TIMEOUT,
    ChatFailedError: status.HTTP_502_BAD_GATEWAY,
    ReportAlreadyRunningError: status.HTTP_409_CONFLICT,
    ReportNotFoundError: status.HTTP_404_NOT_FOUND,
    ReportNotReadyError: status.HTTP_409_CONFLICT,
    
}


def get_http_status(exc: ApplicationError) -> int:
    """
    Resolve HTTP status code using the exception type.

    Supports inheritance, so subclasses can inherit
    the status code of their parent exception.
    """
    for exception_type, status_code in EXCEPTION_STATUS_MAP.items():
        if isinstance(exc, exception_type):
            return status_code

    return status.HTTP_500_INTERNAL_SERVER_ERROR


async def application_exception_handler(
    request: Request,
    exc: ApplicationError,
) -> JSONResponse:

    status_code = get_http_status(exc)

    logger.warning(
        "Application error | path=%s | status=%s | exception=%s",
        request.url.path,
        status_code,
        type(exc).__name__,
    )

    return JSONResponse(
        status_code=status_code,
        content={
            "detail": exc.message,
        },
    )


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:

    logger.warning(
        "Request validation failed | path=%s",
        request.url.path,
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "detail": exc.errors(),
        },
    )


async def database_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:

    logger.exception(
        "Database error | path=%s",
        request.url.path,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "A database error occurred",
        },
    )


async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:

    logger.exception(
        "Unexpected application error | path=%s",
        request.url.path,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": "An unexpected error occurred",
        },
    )


def register_exception_handlers(app: FastAPI) -> None:
    """
    Register centralized exception handlers with FastAPI.
    """

    app.add_exception_handler(
        ApplicationError,
        application_exception_handler,
    )

    app.add_exception_handler(
        RequestValidationError,
        validation_exception_handler,
    )

    app.add_exception_handler(
        SQLAlchemyError,
        database_exception_handler,
    )

    app.add_exception_handler(
        Exception,
        unexpected_exception_handler,
    )
