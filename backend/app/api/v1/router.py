from fastapi import APIRouter

from app.api.v1 import (
    auth,
    cost_accounting,
    credit_risk,
    feasibility,
    financial_markets,
    health,
    islamic_finance,
    project_mgmt,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["Health"])
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(credit_risk.router, prefix="/credit-risk", tags=["Credit Risk"])
api_router.include_router(feasibility.router, prefix="/feasibility", tags=["Feasibility"])
api_router.include_router(
    islamic_finance.router,
    prefix="/islamic",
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
api_router.include_router(
    project_mgmt.router,
    prefix="/project-management",
    tags=["Project Management"],
)
