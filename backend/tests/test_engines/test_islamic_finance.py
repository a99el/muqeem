import pytest

from app.engines.islamic_finance import diminishing_musharakah, murabaha_schedule


def test_murabaha_schedule_known_value() -> None:
    result = murabaha_schedule(1_000_000, 0.05, 36, "monthly")

    assert result["total_selling_price"] == 1_050_000.0
    assert result["installment_amount"] == round(1_050_000 / 36, 2)
    assert len(result["schedule"]) == 36
    assert result["schedule"][-1]["remaining_balance"] == 0.0


def test_murabaha_schedule_zero_profit_rate() -> None:
    result = murabaha_schedule(120_000, 0.0, 12, "monthly")

    assert result["total_profit"] == 0.0
    assert result["profit_rate_pct"] == 0.0


def test_diminishing_musharakah_known_value() -> None:
    result = diminishing_musharakah(1_000_000, 0.20, 0.06, 12)

    assert result["property_value"] == 1_000_000.0
    assert len(result["schedule"]) == 12
    assert result["schedule"][0]["unit_purchase"] == 66_666.67
    assert result["schedule"][0]["rent_payment"] == 4_000.0
    assert result["schedule"][-1]["bank_share_pct"] == 0.0


@pytest.mark.parametrize(
    ("args", "message"),
    [
        ((0, 0.05, 36, "monthly"), "asset_cost"),
        ((1_000_000, -0.01, 36, "monthly"), "profit_rate"),
        ((1_000_000, 0.05, 0, "monthly"), "n_periods"),
        ((1_000_000, 0.05, 36, ""), "period_type"),
        ((float("inf"), 0.05, 36, "monthly"), "asset_cost"),
    ],
)
def test_murabaha_schedule_raises_for_invalid_inputs(
    args: tuple[float, float, int, str],
    message: str,
) -> None:
    with pytest.raises(ValueError, match=message):
        murabaha_schedule(*args)


@pytest.mark.parametrize(
    "args",
    [
        (0, 0.2, 0.06, 12),
        (1_000_000, -0.01, 0.06, 12),
        (1_000_000, 1.0, 0.06, 12),
        (1_000_000, 0.2, -0.01, 12),
        (1_000_000, 0.2, 0.06, 0),
        (1_000_000, float("nan"), 0.06, 12),
    ],
)
def test_diminishing_musharakah_raises_for_invalid_inputs(
    args: tuple[float, float, float, int],
) -> None:
    with pytest.raises(ValueError):
        diminishing_musharakah(*args)

