from fastapi import APIRouter, Depends

from app.core.security import require_api_key
from app.schemas.common import ModuleCapability

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Financial markets module map",
)
async def financial_markets_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="capm", name="Capital Asset Pricing Model", status="planned"),
        ModuleCapability(code="sharpe_ratio", name="Sharpe Ratio", status="planned"),
        ModuleCapability(code="treynor_ratio", name="Treynor Ratio", status="planned"),
    ]
