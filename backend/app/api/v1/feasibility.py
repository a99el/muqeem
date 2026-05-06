from fastapi import APIRouter, Depends, Request, status

from app.api.v1.envelope import run_with_envelope
from app.core.security import require_api_key
from app.schemas.common import APIEnvelope, ModuleCapability
from app.schemas.feasibility import (
    DiscountedCashFlowRequest,
    FeasibilityFullData,
    IRRData,
    NPVData,
    PaybackData,
)
from app.services.feasibility import (
    calculate_full_feasibility as calculate_full_feasibility_service,
)
from app.services.feasibility import (
    calculate_irr as calculate_irr_service,
)
from app.services.feasibility import (
    calculate_npv as calculate_npv_service,
)
from app.services.feasibility import (
    calculate_payback as calculate_payback_service,
)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Feasibility module map",
)
async def feasibility_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="npv", name="Net Present Value", status="available"),
        ModuleCapability(code="irr", name="Internal Rate of Return", status="available"),
        ModuleCapability(
            code="profitability_index",
            name="Profitability Index",
            status="available",
        ),
        ModuleCapability(code="payback", name="Payback Period", status="available"),
    ]


@router.post(
    "/npv",
    response_model=APIEnvelope[NPVData],
    status_code=status.HTTP_200_OK,
)
async def calculate_npv(
    request: Request,
    payload: DiscountedCashFlowRequest,
) -> APIEnvelope[NPVData]:
    return run_with_envelope(request, "feasibility.npv", lambda: calculate_npv_service(payload))


@router.post(
    "/irr",
    response_model=APIEnvelope[IRRData],
    status_code=status.HTTP_200_OK,
)
async def calculate_irr(
    request: Request,
    payload: DiscountedCashFlowRequest,
) -> APIEnvelope[IRRData]:
    return run_with_envelope(
        request,
        "feasibility.irr",
        lambda: calculate_irr_service(payload),
    )


@router.post(
    "/payback",
    response_model=APIEnvelope[PaybackData],
    status_code=status.HTTP_200_OK,
)
async def calculate_payback(
    request: Request,
    payload: DiscountedCashFlowRequest,
) -> APIEnvelope[PaybackData]:
    return run_with_envelope(
        request,
        "feasibility.payback",
        lambda: calculate_payback_service(payload),
    )


@router.post(
    "/full",
    response_model=APIEnvelope[FeasibilityFullData],
    status_code=status.HTTP_200_OK,
)
async def calculate_full_feasibility(
    request: Request,
    payload: DiscountedCashFlowRequest,
) -> APIEnvelope[FeasibilityFullData]:
    return run_with_envelope(
        request,
        "feasibility.full",
        lambda: calculate_full_feasibility_service(payload),
    )
