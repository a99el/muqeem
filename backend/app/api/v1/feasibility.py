from fastapi import APIRouter, Depends

from app.core.security import require_api_key
from app.schemas.common import ModuleCapability

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Feasibility module map",
)
async def feasibility_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="npv", name="Net Present Value", status="planned"),
        ModuleCapability(code="irr", name="Internal Rate of Return", status="planned"),
        ModuleCapability(code="profitability_index", name="Profitability Index", status="planned"),
    ]
