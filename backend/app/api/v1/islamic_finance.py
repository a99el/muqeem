from fastapi import APIRouter, Depends, Request, status

from app.api.v1.envelope import run_with_envelope
from app.core.security import require_api_key
from app.schemas.common import APIEnvelope, ModuleCapability
from app.schemas.islamic import (
    DiminishingMusharakahRequest,
    IslamicFinanceData,
    MurabahaData,
    MurabahaRequest,
)
from app.services.islamic_finance import (
    calculate_diminishing_musharakah as calculate_diminishing_musharakah_service,
)
from app.services.islamic_finance import calculate_murabaha as calculate_murabaha_service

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
            status="available",
        ),
        ModuleCapability(
            code="diminishing_musharakah",
            name="Diminishing Musharakah Schedule",
            status="available",
        ),
    ]


@router.post(
    "/murabaha",
    response_model=APIEnvelope[MurabahaData],
    status_code=status.HTTP_200_OK,
)
async def calculate_murabaha(
    request: Request,
    payload: MurabahaRequest,
) -> APIEnvelope[MurabahaData]:
    return run_with_envelope(
        request,
        "islamic.murabaha",
        lambda: calculate_murabaha_service(payload),
    )


@router.post(
    "/diminishing-musharakah",
    response_model=APIEnvelope[IslamicFinanceData],
    status_code=status.HTTP_200_OK,
)
async def calculate_diminishing_musharakah(
    request: Request,
    payload: DiminishingMusharakahRequest,
) -> APIEnvelope[IslamicFinanceData]:
    return run_with_envelope(
        request,
        "islamic.diminishing_musharakah",
        lambda: calculate_diminishing_musharakah_service(payload),
    )
