from fastapi import APIRouter

from app.api.v1 import (
    cost_accounting,
    credit_risk,
    feasibility,
    financial_markets,
    health,
    islamic_finance,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(credit_risk.router, prefix="/credit-risk", tags=["Credit Risk"])
api_router.include_router(feasibility.router, prefix="/feasibility", tags=["Feasibility"])
api_router.include_router(
    islamic_finance.router,
    prefix="/islamic-finance",
    tags=["Islamic Finance"],
)
api_router.include_router(
    cost_accounting.router,
    prefix="/cost-accounting",
    tags=["Cost Accounting"],
)
api_router.include_router(
    financial_markets.router,
    prefix="/financial-markets",
    tags=["Financial Markets"],
)
