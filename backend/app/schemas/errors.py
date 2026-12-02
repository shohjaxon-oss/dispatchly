"""RFC 9457 Problem Details error schema + platform exceptions."""

from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import ORJSONResponse
from pydantic import BaseModel


class ProblemDetail(BaseModel):
    """RFC 9457 Problem Details for HTTP APIs."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str | None = None
    extensions: dict[str, Any] | None = None


# ── Platform exceptions ───────────────────────────────────────────────────────


class YolbarsError(Exception):
    """Base class for all YOLBARS application errors."""

    status_code: int = 500
    title: str = "Internal Server Error"
    type_uri: str = "about:blank"

    def __init__(self, detail: str, **extensions: object) -> None:
        super().__init__(detail)
        self.detail = detail
        self.extensions = extensions or None


class NotFoundError(YolbarsError):
    status_code = 404
    title = "Not Found"
    type_uri = "https://yolbars.app/errors/not-found"


class UnauthorizedError(YolbarsError):
    status_code = 401
    title = "Unauthorized"
    type_uri = "https://yolbars.app/errors/unauthorized"


class ForbiddenError(YolbarsError):
    status_code = 403
    title = "Forbidden"
    type_uri = "https://yolbars.app/errors/forbidden"


class ConflictError(YolbarsError):
    status_code = 409
    title = "Conflict"
    type_uri = "https://yolbars.app/errors/conflict"


class ValidationError(YolbarsError):
    status_code = 422
    title = "Validation Error"
    type_uri = "https://yolbars.app/errors/validation"


class RateLimitError(YolbarsError):
    status_code = 429
    title = "Too Many Requests"
    type_uri = "https://yolbars.app/errors/rate-limit"


class IdempotencyConflictError(YolbarsError):
    status_code = 409
    title = "Idempotency Conflict"
    type_uri = "https://yolbars.app/errors/idempotency-conflict"


# ── FastAPI exception handlers ────────────────────────────────────────────────


async def yolbars_error_handler(request: Request, exc: YolbarsError) -> ORJSONResponse:
    problem = ProblemDetail(
        type=exc.type_uri,
        title=exc.title,
        status=exc.status_code,
        detail=exc.detail,
        instance=str(request.url),
        extensions=exc.extensions,
    )
    return ORJSONResponse(
        content=problem.model_dump(exclude_none=True),
        status_code=exc.status_code,
        headers={"Content-Type": "application/problem+json"},
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> ORJSONResponse:
    safe_errors: list[dict[str, Any]] = []
    for err in exc.errors():
        item = dict(err)
        if isinstance(item.get("ctx"), dict):
            item["ctx"] = {
                k: str(v) if isinstance(v, BaseException) else v
                for k, v in item["ctx"].items()
            }
        safe_errors.append(item)

    problem = ProblemDetail(
        type="https://dispatchly.app/errors/validation",
        title="Validation Error",
        status=422,
        detail="The request body or parameters failed validation schema.",
        instance=str(request.url),
        extensions={"errors": safe_errors},
    )
    return ORJSONResponse(
        content=problem.model_dump(exclude_none=True),
        status_code=422,
        headers={"Content-Type": "application/problem+json"},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> ORJSONResponse:
    problem = ProblemDetail(
        type="about:blank",
        title="Internal Server Error",
        status=500,
        detail="An unexpected internal server error occurred.",
        instance=str(request.url),
    )
    return ORJSONResponse(
        content=problem.model_dump(exclude_none=True),
        status_code=500,
        headers={"Content-Type": "application/problem+json"},
    )
