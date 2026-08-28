"""
Standardized API Error Handlers and Exceptions.
"""

from __future__ import annotations

import logging
from typing import Any
from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from backend.schemas import ApiErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


class ApiException(Exception):
    """Base API domain exception."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


class InvalidQueryError(ApiException):
    """Raised when user query fails validation or length limits."""

    def __init__(self, message: str = "Query cannot be empty or exceed length limit.") -> None:
        super().__init__(
            code="INVALID_QUERY",
            message=message,
            status_code=status.HTTP_400_BAD_REQUEST,
        )


class ChunkNotFoundError(ApiException):
    """Raised when requested evidence chunk ID does not exist in official corpus."""

    def __init__(self, chunk_id: str) -> None:
        super().__init__(
            code="CHUNK_NOT_FOUND",
            message=f"Evidence chunk with ID '{chunk_id}' was not found in the official corpus.",
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ServiceNotReadyError(ApiException):
    """Raised when backend services or artifacts are not ready."""

    def __init__(self, message: str = "Service components or data artifacts are not fully initialized.") -> None:
        super().__init__(
            code="SERVICE_NOT_READY",
            message=message,
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )


class RequestTimeoutError(ApiException):
    """Raised when clinical query processing times out."""

    def __init__(self, message: str = "The clinical request timed out before a verified answer could be produced.") -> None:
        super().__init__(
            code="REQUEST_TIMEOUT",
            message=message,
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
        )


class GenerationError(ApiException):
    """Raised when LLM generation fails or retries are exhausted."""

    def __init__(self, message: str = "Unable to generate a validated response from the evidence due to provider error.") -> None:
        super().__init__(
            code="GENERATION_ERROR",
            message=message,
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


async def api_exception_handler(request: Request, exc: ApiException) -> JSONResponse:
    """Handle custom ApiException instances."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.warning("API Exception [%s] on %s: %s (req_id=%s)", exc.code, request.url.path, exc.message, request_id)
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=ApiErrorDetail(
                code=exc.code,
                message=exc.message,
                request_id=request_id,
            )
        ).model_dump(),
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle Pydantic request validation errors."""
    request_id = getattr(request.state, "request_id", "unknown")
    err_msgs = [f"{err['loc'][-1]}: {err['msg']}" for err in exc.errors()]
    combined_msg = "; ".join(err_msgs)
    logger.warning("Validation Error on %s: %s (req_id=%s)", request.url.path, combined_msg, request_id)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=ErrorResponse(
            error=ApiErrorDetail(
                code="INVALID_QUERY",
                message=combined_msg or "Invalid request parameters.",
                request_id=request_id,
            )
        ).model_dump(),
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle general Starlette / FastAPI HTTPExceptions."""
    request_id = getattr(request.state, "request_id", "unknown")
    code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=ApiErrorDetail(
                code=code,
                message=str(exc.detail),
                request_id=request_id,
            )
        ).model_dump(),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all unhandled exception handler with sanitization."""
    request_id = getattr(request.state, "request_id", "unknown")
    logger.exception("Unhandled server exception on %s (req_id=%s): %s", request.url.path, request_id, exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=ErrorResponse(
            error=ApiErrorDetail(
                code="INTERNAL_ERROR",
                message="An internal server error occurred while processing your request.",
                request_id=request_id,
            )
        ).model_dump(),
    )
