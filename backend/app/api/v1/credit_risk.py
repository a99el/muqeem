from fastapi import APIRouter, Depends, status

from app.core.security import require_api_key
from app.schemas.common import ModuleCapability
from app.schemas.credit_risk import AltmanZScoreRequest, AltmanZScoreResponse
from app.services.credit_risk import score_altman_z

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Credit risk module map",
)
async def credit_risk_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="altman_z_score", name="Altman Z-Score", status="available"),
        ModuleCapability(
            code="sherwood_default_model",
            name="Sherwood Default Model",
            status="planned",
        ),
    ]


@router.post(
    "/altman-z-score",
    response_model=AltmanZScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Calculate Altman Z-Score",
    description=(
        "Validates the submitted statement values, calculates Altman Z-Score in memory, "
        "and returns the result without persisting client financial data."
    ),
)
async def calculate_altman_z_score(payload: AltmanZScoreRequest) -> AltmanZScoreResponse:
    return score_altman_z(payload)
