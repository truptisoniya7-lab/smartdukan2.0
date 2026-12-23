from typing import Any

import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = structlog.get_logger(__name__)


class ApiError(Exception):
    """RFC 7807 problem+json application error."""

    def __init__(
        self,
        *,
        status: int,
        code: str,
        title: str,
        detail: str,
        errors: dict[str, list[str]] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.title = title
        self.detail = detail
        self.errors = errors


def problem_response(
    *,
    request: Request,
    status: int,
    code: str,
    title: str,
    detail: str,
    errors: dict[str, list[str]] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": f"https://smartdukan.app/errors/{code.lower()}",
        "title": title,
        "status": status,
        "detail": detail,
        "code": code,
        "instance": request.url.path,
    }
    if errors:
        body["errors"] = errors
    return JSONResponse(status_code=status, content=body)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def handle_api_error(request: Request, exc: ApiError) -> JSONResponse:
        if exc.status >= 500:
            logger.error("api_error", code=exc.code, detail=exc.detail, path=request.url.path)
        return problem_response(
            request=request,
            status=exc.status,
            code=exc.code,
            title=exc.title,
            detail="An unexpected error occurred." if exc.status >= 500 else exc.detail,
            errors=exc.errors,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        field_errors: dict[str, list[str]] = {}
        for err in exc.errors():
            loc_parts = [str(part) for part in err.get("loc", []) if part not in {"body", "query", "path"}]
            key = ".".join(loc_parts) or "request"
            field_errors.setdefault(key, []).append(err.get("msg", "Invalid value"))
        return problem_response(
            request=request,
            status=422,
            code="VALIDATION_ERROR",
            title="Validation Error",
            detail="Request validation failed.",
            errors=field_errors,
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        if exc.status_code == 404:
            return problem_response(
                request=request,
                status=404,
                code="NOT_FOUND",
                title="Not Found",
                detail=f"Route {request.method} {request.url.path} not found.",
            )
        return problem_response(
            request=request,
            status=exc.status_code,
            code="HTTP_ERROR",
            title=str(exc.detail) if isinstance(exc.detail, str) else "HTTP Error",
            detail=str(exc.detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_exception", path=request.url.path, error=str(exc))
        return problem_response(
            request=request,
            status=500,
            code="INTERNAL_ERROR",
            title="Internal Server Error",
            detail="An unexpected error occurred.",
        )
