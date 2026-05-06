from fastapi import APIRouter, Depends, Request, status

from app.api.v1.envelope import run_with_envelope
from app.core.security import require_api_key
from app.schemas.common import APIEnvelope, ModuleCapability
from app.schemas.financial_markets import (
    CAPMData,
    CAPMRequest,
    PortfolioData,
    PortfolioRequest,
    SharpeData,
    SharpeRequest,
    TreynorData,
    TreynorRequest,
)
from app.services.financial_markets import calculate_capm as calculate_capm_service
from app.services.financial_markets import calculate_portfolio as calculate_portfolio_service
from app.services.financial_markets import calculate_sharpe as calculate_sharpe_service
from app.services.financial_markets import calculate_treynor as calculate_treynor_service

router = APIRouter(dependencies=[Depends(require_api_key)])


@router.get(
    "/capabilities",
    response_model=list[ModuleCapability],
    summary="Financial markets module map",
)
async def financial_markets_capabilities() -> list[ModuleCapability]:
    return [
        ModuleCapability(code="capm", name="Capital Asset Pricing Model", status="available"),
        ModuleCapability(code="sharpe_ratio", name="Sharpe Ratio", status="available"),
        ModuleCapability(code="treynor_ratio", name="Treynor Ratio", status="available"),
        ModuleCapability(code="jensen_alpha", name="Jensen Alpha", status="available"),
    ]


@router.post("/capm", response_model=APIEnvelope[CAPMData], status_code=status.HTTP_200_OK)
async def calculate_capm(request: Request, payload: CAPMRequest) -> APIEnvelope[CAPMData]:
    return run_with_envelope(
        request,
        "financial_markets.capm",
        lambda: calculate_capm_service(payload),
    )


@router.post("/sharpe", response_model=APIEnvelope[SharpeData], status_code=status.HTTP_200_OK)
async def calculate_sharpe(request: Request, payload: SharpeRequest) -> APIEnvelope[SharpeData]:
    return run_with_envelope(
        request,
        "financial_markets.sharpe",
        lambda: calculate_sharpe_service(payload),
    )


@router.post("/treynor", response_model=APIEnvelope[TreynorData], status_code=status.HTTP_200_OK)
async def calculate_treynor(request: Request, payload: TreynorRequest) -> APIEnvelope[TreynorData]:
    return run_with_envelope(
        request,
        "financial_markets.treynor",
        lambda: calculate_treynor_service(payload),
    )


@router.post(
    "/portfolio",
    response_model=APIEnvelope[PortfolioData],
    status_code=status.HTTP_200_OK,
)
async def calculate_portfolio(
    request: Request,
    payload: PortfolioRequest,
) -> APIEnvelope[PortfolioData]:
    return run_with_envelope(
        request,
        "financial_markets.portfolio",
        lambda: calculate_portfolio_service(payload),
    )
