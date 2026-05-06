import pytest

from app.engines.cost_accounting import (
    break_even_revenue,
    break_even_units,
    degree_of_operating_leverage,
    labor_efficiency_variance,
    labor_rate_variance,
    margin_of_safety,
    material_price_variance,
    material_quantity_variance,
    overhead_variance,
    predetermined_overhead_rate,
)


def test_cost_accounting_known_values() -> None:
    assert break_even_units(10_000, 50, 30) == 500.0
    assert material_price_variance(100, 12, 10) == -200.0
    assert material_quantity_variance(10, 120, 100) == -200.0
    assert labor_rate_variance(80, 12, 10) == -160.0
    assert predetermined_overhead_rate(50_000, 10_000) == 5.0


def test_additional_cost_accounting_known_values() -> None:
    assert break_even_revenue(10_000, 0.4) == 25_000.0
    assert margin_of_safety(150_000, 100_000) == {"mos": 50_000.0, "mos_pct": 33.3333}
    assert margin_of_safety(0, 10_000) == {"mos": -10_000.0, "mos_pct": 0.0}
    assert degree_of_operating_leverage(100_000, 25_000) == 4.0
    assert labor_efficiency_variance(10, 120, 100) == -200.0
    assert overhead_variance(90_000, 100_000) == {
        "variance": 10_000.0,
        "status": "over_applied",
    }
    assert overhead_variance(100_000, 90_000) == {
        "variance": -10_000.0,
        "status": "under_applied",
    }


@pytest.mark.parametrize(
    ("fixed_costs", "price", "variable_cost", "expected"),
    [
        (10_000, 50, 30, 500.0),
        (25_000, 100, 60, 625.0),
        (5_000, 25, 15, 500.0),
        (12_000, 80, 20, 200.0),
        (7_500, 45, 30, 500.0),
    ],
)
def test_break_even_units_parametrized(
    fixed_costs: float,
    price: float,
    variable_cost: float,
    expected: float,
) -> None:
    assert break_even_units(fixed_costs, price, variable_cost) == expected


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (break_even_units, (10_000, 30, 30)),
        (break_even_units, (10_000, 20, 30)),
        (break_even_units, (-1, 50, 30)),
        (break_even_revenue, (10_000, 0)),
        (break_even_revenue, (-1, 0.4)),
        (margin_of_safety, (-1, 100)),
        (margin_of_safety, (100, -1)),
        (degree_of_operating_leverage, (100_000, 0)),
        (material_price_variance, (-1, 12, 10)),
        (material_quantity_variance, (10, -1, 100)),
        (labor_rate_variance, (80, -1, 10)),
        (labor_efficiency_variance, (10, 120, -1)),
        (predetermined_overhead_rate, (50_000, 0)),
        (predetermined_overhead_rate, (-1, 10_000)),
        (overhead_variance, (-1, 10_000)),
        (break_even_units, (10_000, float("inf"), 30)),
    ],
)
def test_cost_accounting_raises_for_invalid_inputs(fn: object, args: tuple[object, ...]) -> None:
    with pytest.raises(ValueError):
        fn(*args)  # type: ignore[operator]

