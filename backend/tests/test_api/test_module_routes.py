import asyncio

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import AsyncSessionLocal
from app.main import app
from app.models.usage_log import UsageLog
from tests.test_api.conftest import AuthAPIKey

client = TestClient(app)


@pytest.mark.parametrize(
    ("path", "payload", "module", "expected_key"),
    [
        (
            "/api/v1/feasibility/npv",
            {"discount_rate": 0.10, "cash_flows": [-1000, 300, 400, 500]},
            "feasibility.npv",
            "npv",
        ),
        (
            "/api/v1/feasibility/irr",
            {"discount_rate": 0.10, "cash_flows": [-1000, 500, 500, 500]},
            "feasibility.irr",
            "irr",
        ),
        (
            "/api/v1/feasibility/payback",
            {"discount_rate": 0.10, "cash_flows": [-500, 300, 300, 300]},
            "feasibility.payback",
            "payback_period",
        ),
        (
            "/api/v1/feasibility/full",
            {"discount_rate": 0.10, "cash_flows": [-1000, 500, 500, 500]},
            "feasibility.full",
            "profitability_index",
        ),
        (
            "/api/v1/islamic/murabaha",
            {"asset_cost": 1_000_000, "profit_rate": 0.05, "n_periods": 36},
            "islamic.murabaha",
            "total_selling_price",
        ),
        (
            "/api/v1/islamic/diminishing-musharakah",
            {
                "property_value": 1_000_000,
                "client_share_pct": 0.20,
                "rental_yield_annual": 0.06,
                "n_periods": 12,
            },
            "islamic.diminishing_musharakah",
            "schedule",
        ),
        (
            "/api/v1/cost-accounting/break-even",
            {"fixed_costs": 10_000, "price": 50, "variable_cost": 30},
            "cost_accounting.break_even",
            "break_even_units",
        ),
        (
            "/api/v1/cost-accounting/variance/material",
            {"actual_qty": 100, "actual_price": 12, "std_price": 10, "std_qty": 90},
            "cost_accounting.variance.material",
            "material_price_variance",
        ),
        (
            "/api/v1/cost-accounting/variance/labor",
            {"actual_hours": 80, "actual_rate": 12, "std_rate": 10, "std_hours": 70},
            "cost_accounting.variance.labor",
            "labor_rate_variance",
        ),
        (
            "/api/v1/cost-accounting/overhead-rate",
            {"budgeted_overhead": 50_000, "budgeted_activity": 10_000},
            "cost_accounting.overhead_rate",
            "predetermined_overhead_rate",
        ),
        (
            "/api/v1/cost-accounting/full-cvp",
            {"fixed_costs": 10_000, "price": 50, "variable_cost": 30, "actual_units": 800},
            "cost_accounting.full_cvp",
            "degree_of_operating_leverage",
        ),
        (
            "/api/v1/financial-markets/capm",
            {"risk_free_rate": 0.03, "beta": 1.2, "market_return": 0.10},
            "financial_markets.capm",
            "expected_return",
        ),
        (
            "/api/v1/financial-markets/sharpe",
            {"portfolio_return": 0.12, "risk_free_rate": 0.03, "std_dev": 0.15},
            "financial_markets.sharpe",
            "sharpe_ratio",
        ),
        (
            "/api/v1/financial-markets/treynor",
            {"portfolio_return": 0.12, "risk_free_rate": 0.03, "beta": 1.2},
            "financial_markets.treynor",
            "treynor_ratio",
        ),
        (
            "/api/v1/financial-markets/portfolio",
            {
                "portfolio_return": 0.12,
                "risk_free_rate": 0.03,
                "std_dev": 0.15,
                "beta": 1.2,
                "market_return": 0.10,
            },
            "financial_markets.portfolio",
            "jensen_alpha",
        ),
        (
            "/api/v1/project-management/pert",
            {
                "activities": [
                    {"id": "A", "optimistic": 2, "most_likely": 4, "pessimistic": 12},
                    {"id": "B", "optimistic": 1, "most_likely": 3, "pessimistic": 5},
                ],
                "target_completion_time": 10,
            },
            "project_management.pert",
            "critical_path_time",
        ),
    ],
)
def test_module_endpoint_returns_standard_envelope(
    professional_api_key: AuthAPIKey,
    path: str,
    payload: dict[str, object],
    module: str,
    expected_key: str,
) -> None:
    response = client.post(path, headers=professional_api_key.headers, json=payload)

    assert response.status_code == 200
    body = response.json()
    assert expected_key in body["data"]
    assert body["meta"]["module"] == module
    assert isinstance(body["meta"]["computed_in_ms"], int)
    assert body["meta"]["api_version"] == "v1"
    assert body["meta"]["request_id"]


def test_module_endpoint_rejects_invalid_input_with_field_error(
    professional_api_key: AuthAPIKey,
) -> None:
    response = client.post(
        "/api/v1/cost-accounting/break-even",
        headers=professional_api_key.headers,
        json={"fixed_costs": 10_000, "price": 0, "variable_cost": 30},
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["field"] == "price"


def test_module_endpoint_audits_metadata_only(professional_api_key: AuthAPIKey) -> None:
    response = client.post(
        "/api/v1/cost-accounting/variance/material",
        headers=professional_api_key.headers,
        json={"actual_qty": 100, "actual_price": 12, "std_price": 10, "std_qty": 90},
    )

    assert response.status_code == 200
    usage_log = asyncio.run(
        _fetch_usage_log(
            professional_api_key,
            "cost_accounting.variance.material",
        )
    )
    assert usage_log is not None
    assert usage_log.api_key_prefix == professional_api_key.prefix
    assert usage_log.http_status == 200
    assert usage_log.latency_ms >= 0
    forbidden_columns = {
        "revenue",
        "assets",
        "cash_flows",
        "results",
        "company_name",
        "actual_qty",
        "actual_price",
    }
    assert forbidden_columns.isdisjoint(UsageLog.__table__.columns.keys())


async def _fetch_usage_log(api_key: AuthAPIKey, module: str) -> UsageLog | None:
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(UsageLog).where(
                UsageLog.tenant_id == api_key.tenant_id,
                UsageLog.module == module,
            )
        )
        return result.scalar_one_or_none()
