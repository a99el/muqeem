from fastapi import APIRouter, Depends

from app.core.security import require_api_key
from app.schemas.common import ModuleCapability

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Islamic finance module map",
)
async def islamic_finance_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(
            code="murabaha_schedule",
            name="Murabaha Payment Schedule",
            status="planned",
        ),
        ModuleCapability(
            code="sharia_amortization",
            name="Sharia-Compliant Amortization",
            status="planned",
        ),
    ]
