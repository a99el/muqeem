import time
from collections.abc import Callable

from fastapi import HTTPException, Request, status

from app.schemas.common import APIEnvelope, ErrorDetail, ErrorEnvelope, ResponseMeta


def run_with_envelope[DataT](
    request: Request,
    module: str,
    compute: Callable[[], DataT],
) -> APIEnvelope[DataT]:
    """Run pure computation and wrap response in the standard v1 envelope."""
    start = time.perf_counter()
    try:
        data = compute()
    except ValueError as exc:
        raise_validation_error(request, str(exc))
    computed_in_ms = max(int((time.perf_counter() - start) * 1000), 0)
    return APIEnvelope(
        data=data,
        meta=ResponseMeta(
            module=module,
            computed_in_ms=computed_in_ms,
            request_id=str(getattr(request.state, "request_id", "")),
            api_version="v1",
        ),
    )


def raise_validation_error(request: Request, message: str, field: str | None = None) -> None:
    """Raise standard validation error envelope."""
    request_id = str(getattr(request.state, "request_id", ""))
    error = ErrorEnvelope(
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            message=message,
            field=field,
            request_id=request_id,
            docs="https://docs.muqeem.sa/errors/VALIDATION_ERROR",
        )
    )
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=error.model_dump())
