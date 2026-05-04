from math import isfinite
from typing import Any

FOUR_PLACES = 4
MONEY_PLACES = 2


def murabaha_schedule(
    asset_cost: float,
    profit_rate: float,
    n_periods: int,
    period_type: str = "monthly",
) -> dict[str, Any]:
    """Murabaha cost-plus sale: total selling price = asset cost * (1 + profit rate)."""
    _validate_positive(asset_cost, "asset_cost")
    _validate_non_negative(profit_rate, "profit_rate")
    _validate_positive_int(n_periods, "n_periods")
    if not period_type:
        raise ValueError("period_type cannot be empty.")

    total_price = asset_cost * (1 + profit_rate)
    installment = total_price / n_periods
    schedule: list[dict[str, float | int]] = []
    balance = total_price

    for period in range(1, n_periods + 1):
        balance -= installment
        schedule.append(
            {
                "period": period,
                "installment": round(installment, MONEY_PLACES),
                "remaining_balance": round(max(balance, 0), MONEY_PLACES),
            }
        )

    return {
        "asset_cost": round(asset_cost, MONEY_PLACES),
        "profit_rate_pct": round(profit_rate * 100, FOUR_PLACES),
        "total_selling_price": round(total_price, MONEY_PLACES),
        "total_profit": round(total_price - asset_cost, MONEY_PLACES),
        "installment_amount": round(installment, MONEY_PLACES),
        "n_periods": n_periods,
        "period_type": period_type,
        "schedule": schedule,
    }


def diminishing_musharakah(
    property_value: float,
    client_share_pct: float,
    rental_yield_annual: float,
    n_periods: int,
) -> dict[str, Any]:
    """Diminishing Musharakah: payment = rent on bank share + periodic unit purchase."""
    _validate_positive(property_value, "property_value")
    _validate_share_pct(client_share_pct, "client_share_pct")
    _validate_non_negative(rental_yield_annual, "rental_yield_annual")
    _validate_positive_int(n_periods, "n_periods")

    bank_share = 1 - client_share_pct
    bank_value = property_value * bank_share
    unit_price = bank_value / n_periods
    monthly_rate = rental_yield_annual / 12
    schedule: list[dict[str, float | int]] = []
    current_bank_share = bank_share

    for period in range(1, n_periods + 1):
        rent = property_value * current_bank_share * monthly_rate
        total = unit_price + rent
        current_bank_share -= unit_price / property_value
        schedule.append(
            {
                "period": period,
                "unit_purchase": round(unit_price, MONEY_PLACES),
                "rent_payment": round(rent, MONEY_PLACES),
                "total_payment": round(total, MONEY_PLACES),
                "bank_share_pct": round(max(current_bank_share * 100, 0), FOUR_PLACES),
            }
        )

    return {"property_value": round(property_value, MONEY_PLACES), "schedule": schedule}


def _validate_positive(value: float, field_name: str) -> None:
    """Validate that a numeric input is finite and greater than zero."""
    _validate_finite(value, field_name)
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")


def _validate_non_negative(value: float, field_name: str) -> None:
    """Validate that a numeric input is finite and not negative."""
    _validate_finite(value, field_name)
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")


def _validate_share_pct(value: float, field_name: str) -> None:
    """Validate that a client ownership share is in decimal percentage form."""
    _validate_finite(value, field_name)
    if value < 0 or value >= 1:
        raise ValueError(f"{field_name} must be at least 0 and less than 1.")


def _validate_positive_int(value: int, field_name: str) -> None:
    """Validate that a period count is positive."""
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")


def _validate_finite(value: float, field_name: str) -> None:
    """Validate that a numeric engine input is finite."""
    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite.")
