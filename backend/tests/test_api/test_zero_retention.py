import asyncio
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from redis.asyncio import Redis
from sqlalchemy import text

from app.core.config import get_settings
from app.db.session import AsyncSessionLocal
from app.main import app
from app.models.usage_log import UsageLog
from tests.test_api.conftest import AuthAPIKey

client = TestClient(app)

USAGE_LOG_COLUMNS = {
    "tenant_id",
    "api_key_prefix",
    "module",
    "http_status",
    "latency_ms",
    "timestamp",
    "request_id",
}


@dataclass(frozen=True)
class EndpointCase:
    path: str
    module: str
    payload: Mapping[str, Any]


ENDPOINT_CASES = [
    EndpointCase(
        path="/api/v1/credit-risk/altman-z-score",
        module="credit_risk.altman_z_score",
        payload={
            "model": "public_manufacturing",
            "working_capital": "812345.17",
            "total_assets": "3412345.23",
            "retained_earnings": "612345.31",
            "ebit": "456789.43",
            "market_value_equity": "2234567.59",
            "book_value_equity": None,
            "total_liabilities": "1432109.67",
            "sales": "5123456.79",
        },
    ),
    EndpointCase(
        path="/api/v1/feasibility/npv",
        module="feasibility.npv",
        payload={
            "discount_rate": 0.087321,
            "cash_flows": [-741239.17, 213457.23, 276541.39, 354219.47],
        },
    ),
    EndpointCase(
        path="/api/v1/feasibility/irr",
        module="feasibility.irr",
        payload={
            "discount_rate": 0.091237,
            "cash_flows": [-832145.19, 321456.27, 329876.37, 341234.49],
        },
    ),
    EndpointCase(
        path="/api/v1/feasibility/payback",
        module="feasibility.payback",
        payload={
            "discount_rate": 0.076543,
            "cash_flows": [-542319.29, 213456.31, 219876.43, 226543.57],
        },
    ),
    EndpointCase(
        path="/api/v1/feasibility/full",
        module="feasibility.full",
        payload={
            "discount_rate": 0.082649,
            "cash_flows": [-934567.37, 398765.41, 412345.53, 426789.61],
        },
    ),
    EndpointCase(
        path="/api/v1/islamic/murabaha",
        module="islamic.murabaha",
        payload={
            "asset_cost": 1456789.13,
            "profit_rate": 0.064321,
            "n_periods": 17,
            "period_type": "monthly",
        },
    ),
    EndpointCase(
        path="/api/v1/islamic/diminishing-musharakah",
        module="islamic.diminishing_musharakah",
        payload={
            "property_value": 2678912.17,
            "client_share_pct": 0.273941,
            "rental_yield_annual": 0.058731,
            "n_periods": 19,
        },
    ),
    EndpointCase(
        path="/api/v1/cost-accounting/break-even",
        module="cost_accounting.break_even",
        payload={"fixed_costs": 67891.23, "price": 543.21, "variable_cost": 234.56},
    ),
    EndpointCase(
        path="/api/v1/cost-accounting/variance/material",
        module="cost_accounting.variance.material",
        payload={
            "actual_qty": 9876.13,
            "actual_price": 43.27,
            "std_price": 39.81,
            "std_qty": 9123.47,
        },
    ),
    EndpointCase(
        path="/api/v1/cost-accounting/variance/labor",
        module="cost_accounting.variance.labor",
        payload={
            "actual_hours": 8765.17,
            "actual_rate": 57.23,
            "std_rate": 51.89,
            "std_hours": 8321.43,
        },
    ),
    EndpointCase(
        path="/api/v1/cost-accounting/overhead-rate",
        module="cost_accounting.overhead_rate",
        payload={"budgeted_overhead": 765432.19, "budgeted_activity": 54321.37},
    ),
    EndpointCase(
        path="/api/v1/cost-accounting/full-cvp",
        module="cost_accounting.full_cvp",
        payload={
            "fixed_costs": 87654.31,
            "price": 654.87,
            "variable_cost": 287.43,
            "actual_units": 432.19,
        },
    ),
    EndpointCase(
        path="/api/v1/financial-markets/capm",
        module="financial_markets.capm",
        payload={"risk_free_rate": 0.034219, "beta": 1.372941, "market_return": 0.112347},
    ),
    EndpointCase(
        path="/api/v1/financial-markets/sharpe",
        module="financial_markets.sharpe",
        payload={
            "portfolio_return": 0.146789,
            "risk_free_rate": 0.032741,
            "std_dev": 0.198731,
        },
    ),
    EndpointCase(
        path="/api/v1/financial-markets/treynor",
        module="financial_markets.treynor",
        payload={
            "portfolio_return": 0.137891,
            "risk_free_rate": 0.031247,
            "beta": 1.214679,
        },
    ),
    EndpointCase(
        path="/api/v1/financial-markets/portfolio",
        module="financial_markets.portfolio",
        payload={
            "portfolio_return": 0.152367,
            "risk_free_rate": 0.029873,
            "std_dev": 0.187349,
            "beta": 1.436721,
            "market_return": 0.109731,
        },
    ),
    EndpointCase(
        path="/api/v1/project-management/pert",
        module="project_management.pert",
        payload={
            "activities": [
                {
                    "id": "ZR_ACTIVITY_ALPHA",
                    "optimistic": 11.37,
                    "most_likely": 18.49,
                    "pessimistic": 31.53,
                },
                {
                    "id": "ZR_ACTIVITY_BETA",
                    "optimistic": 7.21,
                    "most_likely": 13.43,
                    "pessimistic": 24.67,
                },
            ],
            "target_completion_time": 61.29,
        },
    ),
]


@pytest.mark.parametrize("case", ENDPOINT_CASES, ids=lambda case: case.module)
def test_post_endpoint_retains_only_usage_metadata(
    professional_api_key: AuthAPIKey,
    case: EndpointCase,
) -> None:
    request_id = uuid4()
    headers = {
        **professional_api_key.headers,
        "X-Request-ID": str(request_id),
    }
    request_body = _compact_json(case.payload)

    response = client.post(case.path, headers=headers, json=case.payload)

    assert response.status_code == 200
    response_body = response.json()
    response_data = response_body.get("data", response_body)

    retention_state = asyncio.run(_load_retention_state(request_id))
    assert retention_state["usage_log_columns"] == USAGE_LOG_COLUMNS
    assert retention_state["usage_log"] is not None

    usage_log = retention_state["usage_log"]
    assert usage_log["tenant_id"] == str(professional_api_key.tenant_id)
    assert usage_log["api_key_prefix"] == professional_api_key.prefix
    assert usage_log["module"] == case.module
    assert usage_log["http_status"] == 200
    assert usage_log["latency_ms"] >= 0
    assert usage_log["timestamp"]
    assert usage_log["request_id"] == str(request_id)

    db_text = retention_state["db_text"]
    redis_text = retention_state["redis_text"]
    log_text = _read_log_files()

    for token in _financial_tokens(case.payload):
        assert token not in db_text
        assert token not in redis_text
        assert token not in log_text

    assert request_body not in log_text

    response_data_body = _compact_json(response_data)
    for persisted_text in (db_text, redis_text, log_text):
        assert response_data_body not in persisted_text
        for token in _financial_tokens(response_data):
            assert token not in persisted_text


async def _load_retention_state(request_id: UUID) -> dict[str, Any]:
    async with AsyncSessionLocal() as session:
        usage_log = await session.get(UsageLog, request_id)
        usage_log_columns = await session.execute(
            text(
                """
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'usage_logs'
                """
            )
        )
        db_rows = await session.execute(
            text(
                """
                SELECT 'tenants' AS source, to_jsonb(t)::text AS row_data
                FROM tenants t
                UNION ALL
                SELECT 'api_keys' AS source, to_jsonb(k)::text AS row_data
                FROM api_keys k
                UNION ALL
                SELECT 'usage_logs' AS source, to_jsonb(u)::text AS row_data
                FROM usage_logs u
                """
            )
        )

        return {
            "usage_log": _usage_log_to_dict(usage_log) if usage_log else None,
            "usage_log_columns": {str(row[0]) for row in usage_log_columns},
            "db_text": "\n".join(str(row.row_data) for row in db_rows),
            "redis_text": await _read_redis_text(),
        }


def _usage_log_to_dict(usage_log: UsageLog) -> dict[str, Any]:
    return {
        "tenant_id": str(usage_log.tenant_id),
        "api_key_prefix": usage_log.api_key_prefix,
        "module": usage_log.module,
        "http_status": usage_log.http_status,
        "latency_ms": usage_log.latency_ms,
        "timestamp": usage_log.timestamp.isoformat(),
        "request_id": str(usage_log.request_id),
    }


async def _read_redis_text() -> str:
    redis = Redis.from_url(get_settings().redis_url, decode_responses=True)
    try:
        entries: list[str] = []
        async for key in redis.scan_iter(match="*"):
            value_type = await redis.type(key)
            if value_type == "string":
                value = await redis.get(key)
                entries.append(f"{key}={value}")
            elif value_type == "hash":
                value = await redis.hgetall(key)
                entries.append(f"{key}={_compact_json(value)}")
            elif value_type in {"list", "set", "zset"}:
                entries.append(str(key))
        return "\n".join(entries)
    finally:
        await redis.aclose()


def _read_log_files() -> str:
    backend_root = Path(__file__).resolve().parents[2]
    excluded_parts = {".venv", ".pytest_cache", ".ruff_cache", "__pycache__"}
    log_parts: list[str] = []
    for path in backend_root.rglob("*.log"):
        if excluded_parts.intersection(path.parts):
            continue
        log_parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    return "\n".join(log_parts)


def _compact_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def _financial_tokens(value: Any) -> set[str]:
    tokens: set[str] = set()
    _collect_financial_tokens(value, tokens)
    return tokens


def _collect_financial_tokens(value: Any, tokens: set[str]) -> None:
    if isinstance(value, Mapping):
        for item in value.values():
            _collect_financial_tokens(item, tokens)
    elif isinstance(value, list | tuple):
        for item in value:
            _collect_financial_tokens(item, tokens)
    elif isinstance(value, int | float):
        token = _compact_json(value)
        if "." in token or abs(value) >= 1_000:
            tokens.add(token)
    elif isinstance(value, str) and _looks_like_financial_number(value):
        tokens.add(value)


def _looks_like_financial_number(value: str) -> bool:
    stripped = value.strip().lstrip("-")
    return "." in stripped and stripped.replace(".", "", 1).isdigit()
