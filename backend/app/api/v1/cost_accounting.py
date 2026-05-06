from fastapi import APIRouter, Depends, Request, status

from app.api.v1.envelope import run_with_envelope
from app.core.security import require_api_key
from app.schemas.common import APIEnvelope, ModuleCapability
from app.schemas.cost_accounting import (
    BreakEvenData,
    BreakEvenRequest,
    FullCVPData,
    FullCVPRequest,
    LaborVarianceData,
    LaborVarianceRequest,
    MaterialVarianceData,
    MaterialVarianceRequest,
    OverheadRateData,
    OverheadRateRequest,
)
from app.services.cost_accounting import (
    calculate_break_even as calculate_break_even_service,
)
from app.services.cost_accounting import (
    calculate_full_cvp as calculate_full_cvp_service,
)
from app.services.cost_accounting import (
    calculate_labor_variance as calculate_labor_variance_service,
)
from app.services.cost_accounting import (
    calculate_material_variance as calculate_material_variance_service,
)
from app.services.cost_accounting import (
    calculate_overhead_rate as calculate_overhead_rate_service,
)

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Cost accounting module map",
)
async def cost_accounting_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="cvp_break_even", name="CVP Break-Even Analysis", status="available"),
        ModuleCapability(
            code="standard_costing",
            name="Material and Labor Variance Analysis",
            status="available",
        ),
        ModuleCapability(
            code="overhead_rate",
            name="Predetermined Overhead Rate",
            status="available",
        ),
    ]


@router.post(
    "/break-even",
    response_model=APIEnvelope[BreakEvenData],
    status_code=status.HTTP_200_OK,
)
async def calculate_break_even(
    request: Request,
    payload: BreakEvenRequest,
) -> APIEnvelope[BreakEvenData]:
    return run_with_envelope(
        request,
        "cost_accounting.break_even",
        lambda: calculate_break_even_service(payload),
    )


@router.post(
    "/variance/material",
    response_model=APIEnvelope[MaterialVarianceData],
    status_code=status.HTTP_200_OK,
)
async def calculate_material_variance(
    request: Request,
    payload: MaterialVarianceRequest,
) -> APIEnvelope[MaterialVarianceData]:
    return run_with_envelope(
        request,
        "cost_accounting.variance.material",
        lambda: calculate_material_variance_service(payload),
    )


@router.post(
    "/variance/labor",
    response_model=APIEnvelope[LaborVarianceData],
    status_code=status.HTTP_200_OK,
)
async def calculate_labor_variance(
    request: Request,
    payload: LaborVarianceRequest,
) -> APIEnvelope[LaborVarianceData]:
    return run_with_envelope(
        request,
        "cost_accounting.variance.labor",
        lambda: calculate_labor_variance_service(payload),
    )


@router.post(
    "/overhead-rate",
    response_model=APIEnvelope[OverheadRateData],
    status_code=status.HTTP_200_OK,
)
async def calculate_overhead_rate(
    request: Request,
    payload: OverheadRateRequest,
) -> APIEnvelope[OverheadRateData]:
    return run_with_envelope(
        request,
        "cost_accounting.overhead_rate",
        lambda: calculate_overhead_rate_service(payload),
    )


@router.post(
    "/full-cvp",
    response_model=APIEnvelope[FullCVPData],
    status_code=status.HTTP_200_OK,
)
async def calculate_full_cvp(
    request: Request,
    payload: FullCVPRequest,
) -> APIEnvelope[FullCVPData]:
    return run_with_envelope(
        request,
        "cost_accounting.full_cvp",
        lambda: calculate_full_cvp_service(payload),
    )
