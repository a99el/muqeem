import pytest

import app.engines.feasibility as feasibility
from app.engines.feasibility import (
    _bisect_root,
    _find_irr_bracket,
    discounted_payback,
    irr,
    npv,
    payback_period,
    profitability_index,
)


def test_npv_known_value() -> None:
    assert npv(0.10, [-1000, 300, 400, 500]) == pytest.approx(-21.04, abs=0.01)


def test_npv_user_specified_value() -> None:
    assert npv(0.10, [-1000, 400, 400, 400]) == pytest.approx(-5.2592, abs=0.0001)


def test_npv_positive_value() -> None:
    assert npv(0.10, [-1000, 500, 400, 400]) > 0


def test_irr_known_value() -> None:
    assert irr([-1000, 500, 500, 500]) == pytest.approx(0.2337, abs=0.001)


def test_profitability_index_known_value() -> None:
    assert profitability_index(250, -1000) == 1.25


def test_payback_period_between_second_and_third_period() -> None:
    result = payback_period([-500, 200, 200, 200])

    assert 2 < result < 3


def test_discounted_payback_known_value() -> None:
    assert discounted_payback(0.10, [-1000, 500, 500, 500]) == pytest.approx(2.352, abs=0.001)


def test_payback_period_returns_infinity_if_unrecovered() -> None:
    assert payback_period([-500, 100, -50, 100]) == float("inf")


def test_discounted_payback_returns_infinity_if_unrecovered() -> None:
    assert discounted_payback(0.10, [-500, 100, -50, 100]) == float("inf")


@pytest.mark.parametrize(
    ("rate", "cash_flows", "expected"),
    [
        (0.00, [-1000, 250, 250, 250, 250], 0.0),
        (0.05, [-1000, 400, 400, 400], 89.2992),
        (0.10, [-500, 200, 200, 200], -2.6296),
        (0.12, [-2000, 800, 900, 1000], 143.5405),
        (0.20, [-1000, 600, 600], -83.3333),
    ],
)
def test_npv_parametrized(rate: float, cash_flows: list[float], expected: float) -> None:
    assert npv(rate, cash_flows) == pytest.approx(expected, abs=0.0001)


@pytest.mark.parametrize(
    "cash_flows",
    [
        [],
        [100, 200, 300],
        [-100, -200, -300],
    ],
)
def test_irr_rejects_invalid_cash_flows(cash_flows: list[float]) -> None:
    with pytest.raises(ValueError):
        irr(cash_flows)


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (npv, (-1.0, [-100, 50])),
        (npv, (0.1, [])),
        (npv, (float("inf"), [-100, 50])),
        (npv, (0.1, [-100, float("nan")])),
        (profitability_index, (100, 0)),
        (payback_period, ([],)),
        (payback_period, ([100, 50],)),
        (discounted_payback, (-1.0, [-100, 50])),
        (discounted_payback, (0.1, [100, 50])),
    ],
)
def test_feasibility_raises_for_invalid_inputs(fn: object, args: tuple[object, ...]) -> None:
    with pytest.raises(ValueError):
        fn(*args)  # type: ignore[operator]


def test_irr_raises_when_no_bracketed_solution() -> None:
    with pytest.raises(ValueError, match="no bracketed solution"):
        irr([-1000, 1])


def test_irr_private_bracket_helpers_cover_exact_root_cases() -> None:
    assert _find_irr_bracket(lambda rate: 0 if rate == -0.999 else 1) == (-0.999, -0.999)
    assert _find_irr_bracket(lambda rate: 0 if rate == -0.95 else 1) == (-0.95, -0.95)
    assert _bisect_root(lambda rate: rate, 0, 0) == 0


def test_bisect_root_falls_back_after_iteration_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(feasibility, "range", lambda _: [], raising=False)

    assert _bisect_root(lambda rate: rate + 1, 0, 2) == 1
