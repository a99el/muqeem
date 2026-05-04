from math import isfinite
from typing import Any

FOUR_PLACES = 4


def break_even_units(fixed_costs: float, price: float, variable_cost: float) -> float:
    """BEP units = fixed costs / (price - variable cost). Source: CVP analysis."""
    _validate_non_negative(fixed_costs, "fixed_costs")
    _validate_finite(price, "price")
    _validate_finite(variable_cost, "variable_cost")
    contribution_margin = price - variable_cost
    if contribution_margin <= 0:
        raise ValueError("Contribution margin must be positive.")
    return _round_float(fixed_costs / contribution_margin)


def break_even_revenue(fixed_costs: float, cm_ratio: float) -> float:
    """BEP revenue = fixed costs / contribution margin ratio. Source: CVP analysis."""
    _validate_non_negative(fixed_costs, "fixed_costs")
    _validate_finite(cm_ratio, "cm_ratio")
    if cm_ratio <= 0:
        raise ValueError("CM ratio must be positive.")
    return _round_float(fixed_costs / cm_ratio)


def margin_of_safety(actual_sales: float, bep_sales: float) -> dict[str, float]:
    """Margin of safety = actual sales - break-even sales. Source: CVP analysis."""
    _validate_non_negative(actual_sales, "actual_sales")
    _validate_non_negative(bep_sales, "bep_sales")
    margin = actual_sales - bep_sales
    margin_pct = (margin / actual_sales * 100) if actual_sales else 0.0
    return {"mos": _round_float(margin), "mos_pct": _round_float(margin_pct)}


def degree_of_operating_leverage(contribution_margin: float, operating_income: float) -> float:
    """DOL = contribution margin / operating income. Source: CVP operating leverage."""
    _validate_finite(contribution_margin, "contribution_margin")
    _validate_finite(operating_income, "operating_income")
    if operating_income == 0:
        raise ValueError("Operating income cannot be zero.")
    return _round_float(contribution_margin / operating_income)


def material_price_variance(actual_qty: float, actual_price: float, std_price: float) -> float:
    """MPV = (standard price - actual price) * actual quantity. Source: standard costing."""
    _validate_non_negative(actual_qty, "actual_qty")
    _validate_non_negative(actual_price, "actual_price")
    _validate_non_negative(std_price, "std_price")
    return _round_float((std_price - actual_price) * actual_qty)


def material_quantity_variance(std_price: float, actual_qty: float, std_qty: float) -> float:
    """MQV = (standard quantity - actual quantity) * standard price. Source: standard costing."""
    _validate_non_negative(std_price, "std_price")
    _validate_non_negative(actual_qty, "actual_qty")
    _validate_non_negative(std_qty, "std_qty")
    return _round_float((std_qty - actual_qty) * std_price)


def labor_rate_variance(actual_hours: float, actual_rate: float, std_rate: float) -> float:
    """LRV = (standard rate - actual rate) * actual hours. Source: standard costing."""
    _validate_non_negative(actual_hours, "actual_hours")
    _validate_non_negative(actual_rate, "actual_rate")
    _validate_non_negative(std_rate, "std_rate")
    return _round_float((std_rate - actual_rate) * actual_hours)


def labor_efficiency_variance(std_rate: float, actual_hours: float, std_hours: float) -> float:
    """LEV = (standard hours - actual hours) * standard rate. Source: standard costing."""
    _validate_non_negative(std_rate, "std_rate")
    _validate_non_negative(actual_hours, "actual_hours")
    _validate_non_negative(std_hours, "std_hours")
    return _round_float((std_hours - actual_hours) * std_rate)


def predetermined_overhead_rate(budgeted_overhead: float, budgeted_activity: float) -> float:
    """POHR = budgeted overhead / budgeted activity level. Source: job-order costing."""
    _validate_non_negative(budgeted_overhead, "budgeted_overhead")
    _validate_finite(budgeted_activity, "budgeted_activity")
    if budgeted_activity == 0:
        raise ValueError("Budgeted activity cannot be zero.")
    return _round_float(budgeted_overhead / budgeted_activity)


def overhead_variance(actual_overhead: float, applied_overhead: float) -> dict[str, Any]:
    """Overhead variance = applied overhead - actual overhead. Source: job-order costing."""
    _validate_non_negative(actual_overhead, "actual_overhead")
    _validate_non_negative(applied_overhead, "applied_overhead")
    variance = applied_overhead - actual_overhead
    status = "over_applied" if variance > 0 else "under_applied"
    return {"variance": _round_float(variance), "status": status}


def _validate_non_negative(value: float, field_name: str) -> None:
    """Validate that a numeric input is finite and not negative."""
    _validate_finite(value, field_name)
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")


def _validate_finite(value: float, field_name: str) -> None:
    """Validate that a numeric engine input is finite."""
    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite.")


def _round_float(value: float) -> float:
    """Round direct float engine outputs to four decimal places."""
    return round(value, FOUR_PLACES)
