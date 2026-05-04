from collections.abc import Callable
from math import isfinite

FOUR_PLACES = 4


def npv(rate: float, cash_flows: list[float]) -> float:
    """NPV = sum(CF_t / (1 + r)^t). Source: standard DCF capital budgeting formula."""
    _validate_rate(rate)
    _validate_cash_flows(cash_flows)

    value = sum(cf / (1 + rate) ** period for period, cf in enumerate(cash_flows))
    return _round_float(value)


def irr(cash_flows: list[float]) -> float:
    """IRR is the discount rate where NPV = 0, solved with Brent-style bracketing."""
    _validate_cash_flows(cash_flows, minimum_length=2)
    if not any(cf < 0 for cf in cash_flows) or not any(cf > 0 for cf in cash_flows):
        raise ValueError("Cash flows must include at least one negative and one positive value.")

    def objective(rate: float) -> float:
        return sum(cf / (1 + rate) ** period for period, cf in enumerate(cash_flows))

    lower, upper = _find_irr_bracket(objective)
    root = _bisect_root(objective, lower, upper)
    return _round_float(root)


def profitability_index(npv_value: float, initial_investment: float) -> float:
    """PI = (NPV + abs(initial investment)) / abs(initial investment). Source: DCF budgeting."""
    _validate_finite(npv_value, "npv_value")
    _validate_finite(initial_investment, "initial_investment")
    if initial_investment == 0:
        raise ValueError("Initial investment cannot be zero.")

    return _round_float((npv_value + abs(initial_investment)) / abs(initial_investment))


def payback_period(cash_flows: list[float]) -> float:
    """Payback period = exact period when cumulative nominal cash inflows recover initial outlay."""
    _validate_cash_flows(cash_flows, minimum_length=2)
    if cash_flows[0] >= 0:
        raise ValueError("First cash flow must be a negative initial outlay.")

    cumulative, outlay = 0.0, abs(cash_flows[0])
    for period, cash_flow in enumerate(cash_flows[1:], 1):
        if cash_flow <= 0:
            cumulative += cash_flow
            continue
        cumulative += cash_flow
        if cumulative >= outlay:
            return _round_float(period - (cumulative - outlay) / cash_flow)
    return float("inf")


def discounted_payback(rate: float, cash_flows: list[float]) -> float:
    """Discounted payback = recovery period using CF_t / (1 + r)^t present values."""
    _validate_rate(rate)
    _validate_cash_flows(cash_flows, minimum_length=2)
    if cash_flows[0] >= 0:
        raise ValueError("First cash flow must be a negative initial outlay.")

    cumulative, outlay = 0.0, abs(cash_flows[0])
    for period, cash_flow in enumerate(cash_flows[1:], 1):
        present_value = cash_flow / (1 + rate) ** period
        if present_value <= 0:
            cumulative += present_value
            continue
        cumulative += present_value
        if cumulative >= outlay:
            return _round_float(period - (cumulative - outlay) / present_value)
    return float("inf")


def _find_irr_bracket(objective: Callable[[float], float]) -> tuple[float, float]:
    """Find a sign-changing rate interval for IRR root solving."""
    candidate_rates = [
        -0.999,
        -0.95,
        -0.9,
        -0.75,
        -0.5,
        -0.25,
        0.0,
        0.1,
        0.25,
        0.5,
        1.0,
        2.0,
        5.0,
        10.0,
    ]

    previous_rate = candidate_rates[0]
    previous_value = objective(previous_rate)
    for current_rate in candidate_rates[1:]:
        current_value = objective(current_rate)
        if previous_value == 0:
            return previous_rate, previous_rate
        if current_value == 0:
            return current_rate, current_rate
        if previous_value * current_value < 0:
            return previous_rate, current_rate
        previous_rate, previous_value = current_rate, current_value

    raise ValueError("IRR has no bracketed solution in the supported range.")


def _bisect_root(objective: Callable[[float], float], lower: float, upper: float) -> float:
    """Solve a bracketed one-dimensional root using bisection."""
    if lower == upper:
        return lower

    lower_value = objective(lower)
    for _ in range(200):
        midpoint = (lower + upper) / 2
        midpoint_value = objective(midpoint)
        if abs(midpoint_value) < 1e-12 or abs(upper - lower) < 1e-12:
            return midpoint
        if lower_value * midpoint_value <= 0:
            upper = midpoint
        else:
            lower = midpoint
            lower_value = midpoint_value
    return (lower + upper) / 2


def _validate_rate(rate: float) -> None:
    """Validate that a discount rate is finite and above the -100 percent singularity."""
    _validate_finite(rate, "rate")
    if rate <= -1:
        raise ValueError("Rate must be greater than -1.")


def _validate_cash_flows(cash_flows: list[float], minimum_length: int = 1) -> None:
    """Validate cash flow list length and finite values."""
    if len(cash_flows) < minimum_length:
        raise ValueError(f"Cash flows must contain at least {minimum_length} value(s).")
    for index, cash_flow in enumerate(cash_flows):
        _validate_finite(cash_flow, f"cash_flows[{index}]")


def _validate_finite(value: float, field_name: str) -> None:
    """Validate that a numeric engine input is finite."""
    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite.")


def _round_float(value: float) -> float:
    """Round direct float engine outputs to four decimal places."""
    return round(value, FOUR_PLACES)
