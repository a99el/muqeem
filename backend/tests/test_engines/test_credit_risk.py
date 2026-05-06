from decimal import Decimal

import pytest

from app.engines.credit_risk import (
    AltmanInput,
    AltmanModelType,
    AltmanRiskZone,
    calculate_altman_z_score,
)


def test_public_altman_z_score_safe_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PUBLIC_MANUFACTURING,
            working_capital=Decimal("1200000"),
            total_assets=Decimal("5000000"),
            retained_earnings=Decimal("900000"),
            ebit=Decimal("750000"),
            market_value_equity=Decimal("3200000"),
            total_liabilities=Decimal("2100000"),
            sales=Decimal("6800000"),
        )
    )

    assert result.z_score == Decimal("3.3093")
    assert result.zone == AltmanRiskZone.SAFE


def test_private_altman_z_score_grey_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PRIVATE_MANUFACTURING,
            working_capital=Decimal("250000"),
            total_assets=Decimal("2000000"),
            retained_earnings=Decimal("100000"),
            ebit=Decimal("160000"),
            book_value_equity=Decimal("700000"),
            total_liabilities=Decimal("1300000"),
            sales=Decimal("1900000"),
        )
    )

    assert result.z_score == Decimal("1.5548")
    assert result.zone == AltmanRiskZone.GREY


def test_public_altman_z_score_grey_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PUBLIC_MANUFACTURING,
            working_capital=Decimal("100000"),
            total_assets=Decimal("1000000"),
            retained_earnings=Decimal("100000"),
            ebit=Decimal("100000"),
            market_value_equity=Decimal("500000"),
            total_liabilities=Decimal("500000"),
            sales=Decimal("1000000"),
        )
    )

    assert result.zone == AltmanRiskZone.GREY


def test_public_altman_z_score_distress_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PUBLIC_MANUFACTURING,
            working_capital=Decimal("-200000"),
            total_assets=Decimal("1000000"),
            retained_earnings=Decimal("-100000"),
            ebit=Decimal("50000"),
            market_value_equity=Decimal("200000"),
            total_liabilities=Decimal("900000"),
            sales=Decimal("500000"),
        )
    )

    assert result.zone == AltmanRiskZone.DISTRESS


def test_private_altman_z_score_safe_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PRIVATE_MANUFACTURING,
            working_capital=Decimal("1200000"),
            total_assets=Decimal("5000000"),
            retained_earnings=Decimal("900000"),
            ebit=Decimal("750000"),
            book_value_equity=Decimal("5000000"),
            total_liabilities=Decimal("2100000"),
            sales=Decimal("6800000"),
        )
    )

    assert result.zone == AltmanRiskZone.SAFE


def test_private_altman_z_score_distress_zone() -> None:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType.PRIVATE_MANUFACTURING,
            working_capital=Decimal("-200000"),
            total_assets=Decimal("1000000"),
            retained_earnings=Decimal("-100000"),
            ebit=Decimal("50000"),
            book_value_equity=Decimal("200000"),
            total_liabilities=Decimal("900000"),
            sales=Decimal("500000"),
        )
    )

    assert result.zone == AltmanRiskZone.DISTRESS


def test_altman_rejects_unsupported_model() -> None:
    with pytest.raises(ValueError, match="Unsupported Altman model"):
        calculate_altman_z_score(
            AltmanInput(
                model="unsupported",
                working_capital=Decimal("1"),
                total_assets=Decimal("100"),
                retained_earnings=Decimal("1"),
                ebit=Decimal("1"),
                total_liabilities=Decimal("100"),
                sales=Decimal("1"),
            )
        )


def test_altman_rejects_missing_public_equity() -> None:
    with pytest.raises(ValueError, match="market_value_equity is required"):
        calculate_altman_z_score(
            AltmanInput(
                model=AltmanModelType.PUBLIC_MANUFACTURING,
                working_capital=Decimal("1"),
                total_assets=Decimal("100"),
                retained_earnings=Decimal("1"),
                ebit=Decimal("1"),
                total_liabilities=Decimal("100"),
                sales=Decimal("1"),
            )
        )


@pytest.mark.parametrize("field_name", ["total_assets", "total_liabilities"])
def test_altman_rejects_zero_denominators(field_name: str) -> None:
    values = {
        "model": AltmanModelType.PUBLIC_MANUFACTURING,
        "working_capital": Decimal("1"),
        "total_assets": Decimal("100"),
        "retained_earnings": Decimal("1"),
        "ebit": Decimal("1"),
        "market_value_equity": Decimal("1"),
        "total_liabilities": Decimal("100"),
        "sales": Decimal("1"),
    }
    values[field_name] = Decimal("0")

    with pytest.raises(ValueError, match="must be greater than zero"):
        calculate_altman_z_score(AltmanInput(**values))
