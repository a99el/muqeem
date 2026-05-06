from fastapi import APIRouter, Depends, Request, status

from app.api.v1.envelope import run_with_envelope
from app.core.security import require_api_key
from app.schemas.common import APIEnvelope
from app.schemas.project_mgmt import PERTData, PERTRequest
from app.services.project_mgmt import calculate_pert as calculate_pert_service

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.post("/pert", response_model=APIEnvelope[PERTData], status_code=status.HTTP_200_OK)
async def calculate_pert(request: Request, payload: PERTRequest) -> APIEnvelope[PERTData]:
    return run_with_envelope(
        request,
        "project_management.pert",
        lambda: calculate_pert_service(payload),
    )
