from fastapi.testclient import TestClient

from app.main import app
from tests.test_api.conftest import AuthAPIKey

client = TestClient(app)


def test_altman_endpoint_returns_score_without_retention(
    professional_api_key: AuthAPIKey,
) -> None:
    response = client.post(
        "/api/v1/credit-risk/altman-z-score",
        headers=professional_api_key.headers,
        json={
            "model": "public_manufacturing",
            "working_capital": "1200000.00",
            "total_assets": "5000000.00",
            "retained_earnings": "900000.00",
            "ebit": "750000.00",
            "market_value_equity": "3200000.00",
            "book_value_equity": None,
            "total_liabilities": "2100000.00",
            "sales": "6800000.00",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["z_score"] == "3.3093"
    assert body["zone"] == "safe_zone"
    assert body["retention_policy"] == "zero_data_retention"
    assert response.headers["Cache-Control"] == "no-store"


def test_altman_endpoint_rejects_missing_public_equity_value(
    professional_api_key: AuthAPIKey,
) -> None:
    response = client.post(
        "/api/v1/credit-risk/altman-z-score",
        headers=professional_api_key.headers,
        json={
            "model": "public_manufacturing",
            "working_capital": "1200000.00",
            "total_assets": "5000000.00",
            "retained_earnings": "900000.00",
            "ebit": "750000.00",
            "total_liabilities": "2100000.00",
            "sales": "6800000.00",
        },
    )

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
