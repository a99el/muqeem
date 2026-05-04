from fastapi import APIRouter, Depends

from app.core.security import require_api_key
from app.schemas.common import ModuleCapability

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Cost accounting module map",
)
async def cost_accounting_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="cvp_break_even", name="CVP Break-Even Analysis", status="planned"),
        ModuleCapability(
            code="standard_costing",
            name="Material and Labor Variance Analysis",
            status="planned",
        ),
        ModuleCapability(
            code="overhead_rate",
            name="Predetermined Overhead Rate",
            status="planned",
        ),
    ]
