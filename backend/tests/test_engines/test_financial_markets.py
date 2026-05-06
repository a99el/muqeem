import pytest

from app.engines.financial_markets import (
    beta_coefficient,
    capm,
    jensen_alpha,
    sharpe_ratio,
    treynor_ratio,
)


def test_financial_markets_known_values() -> None:
    assert capm(0.03, 1.2, 0.10) == 0.114
    assert sharpe_ratio(0.12, 0.03, 0.15) == 0.6
    assert treynor_ratio(0.12, 0.03, 1.2) == 0.075
    assert jensen_alpha(0.12, 0.03, 1.2, 0.10) == 0.006


def test_beta_coefficient_known_value() -> None:
    assert beta_coefficient(0.024, 0.02) == 1.2


@pytest.mark.parametrize(
    ("risk_free_rate", "beta", "market_return", "expected"),
    [
        (0.03, 1.2, 0.10, 0.114),
        (0.02, 1.0, 0.08, 0.08),
        (0.04, 0.8, 0.09, 0.08),
        (0.01, 1.5, 0.07, 0.1),
        (0.05, -0.5, 0.09, 0.03),
    ],
)
def test_capm_parametrized(
    risk_free_rate: float,
    beta: float,
    market_return: float,
    expected: float,
) -> None:
    assert capm(risk_free_rate, beta, market_return) == expected


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (sharpe_ratio, (0.12, 0.03, 0.0)),
        (treynor_ratio, (0.12, 0.03, 0.0)),
        (beta_coefficient, (0.024, 0.0)),
        (capm, (float("nan"), 1.2, 0.10)),
        (sharpe_ratio, (0.12, float("inf"), 0.15)),
    ],
)
def test_financial_markets_raises_for_invalid_inputs(
    fn: object,
    args: tuple[object, ...],
) -> None:
    with pytest.raises(ValueError):
        fn(*args)  # type: ignore[operator]

