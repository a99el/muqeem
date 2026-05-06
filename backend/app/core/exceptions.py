from fastapi import Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


async def validation_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Convert Pydantic validation errors to standard 400 field-level envelopes."""
    if not isinstance(exc, RequestValidationError):
        raise exc
    first_error = exc.errors()[0] if exc.errors() else {}
    field = ".".join(str(part) for part in first_error.get("loc", []) if part != "body") or None
    message = str(first_error.get("msg", "Invalid request."))
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "error": {
                "code": "VALIDATION_ERROR",
                "message": message,
                "field": field,
                "request_id": str(getattr(request.state, "request_id", "")),
                "docs": "https://docs.muqeem.sa/errors/VALIDATION_ERROR",
            }
        },
    )


async def http_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Return HTTP exceptions as standard error envelopes where possible."""
    if not isinstance(exc, HTTPException):
        raise exc
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)

    code = "HTTP_ERROR"
    if exc.status_code == status.HTTP_401_UNAUTHORIZED:
        code = "UNAUTHORIZED"
    elif exc.status_code == status.HTTP_429_TOO_MANY_REQUESTS:
        code = "RATE_LIMIT_EXCEEDED"

    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "error": {
                "code": code,
                "message": str(exc.detail),
                "field": None,
                "request_id": str(getattr(request.state, "request_id", "")),
                "docs": f"https://docs.muqeem.sa/errors/{code}",
            }
        },
    )
