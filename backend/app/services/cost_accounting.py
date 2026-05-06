from app.engines.cost_accounting import (
    break_even_revenue,
    break_even_units,
    degree_of_operating_leverage,
    labor_efficiency_variance,
    labor_rate_variance,
    margin_of_safety,
    material_price_variance,
    material_quantity_variance,
    predetermined_overhead_rate,
)
from app.schemas.cost_accounting import (
    BreakEvenData,
    BreakEvenRequest,
    FullCVPData,
    FullCVPRequest,
    LaborVarianceData,
    LaborVarianceRequest,
    MaterialVarianceData,
    MaterialVarianceRequest,
    OverheadRateData,
    OverheadRateRequest,
)


def calculate_break_even(payload: BreakEvenRequest) -> BreakEvenData:
    return _break_even_data(payload.fixed_costs, payload.price, payload.variable_cost)


def calculate_material_variance(payload: MaterialVarianceRequest) -> MaterialVarianceData:
    return MaterialVarianceData(
        material_price_variance=material_price_variance(
            payload.actual_qty,
            payload.actual_price,
            payload.std_price,
        ),
        material_quantity_variance=material_quantity_variance(
            payload.std_price,
            payload.actual_qty,
            payload.std_qty,
        ),
    )


def calculate_labor_variance(payload: LaborVarianceRequest) -> LaborVarianceData:
    return LaborVarianceData(
        labor_rate_variance=labor_rate_variance(
            payload.actual_hours,
            payload.actual_rate,
            payload.std_rate,
        ),
        labor_efficiency_variance=labor_efficiency_variance(
            payload.std_rate,
            payload.actual_hours,
            payload.std_hours,
        ),
    )


def calculate_overhead_rate(payload: OverheadRateRequest) -> OverheadRateData:
    return OverheadRateData(
        predetermined_overhead_rate=predetermined_overhead_rate(
            payload.budgeted_overhead,
            payload.budgeted_activity,
        )
    )


def calculate_full_cvp(payload: FullCVPRequest) -> FullCVPData:
    break_even = _break_even_data(payload.fixed_costs, payload.price, payload.variable_cost)
    actual_sales = payload.price * payload.actual_units
    total_contribution_margin = break_even.contribution_margin * payload.actual_units
    operating_income = total_contribution_margin - payload.fixed_costs
    margin = margin_of_safety(actual_sales, break_even.break_even_revenue)
    return FullCVPData(
        **break_even.model_dump(),
        actual_sales=round(actual_sales, 4),
        margin_of_safety=margin["mos"],
        margin_of_safety_pct=margin["mos_pct"],
        degree_of_operating_leverage=degree_of_operating_leverage(
            total_contribution_margin,
            operating_income,
        ),
    )


def _break_even_data(fixed_costs: float, price: float, variable_cost: float) -> BreakEvenData:
    contribution_margin = price - variable_cost
    contribution_margin_ratio = contribution_margin / price
    return BreakEvenData(
        break_even_units=break_even_units(fixed_costs, price, variable_cost),
        break_even_revenue=break_even_revenue(fixed_costs, contribution_margin_ratio),
        contribution_margin=round(contribution_margin, 4),
        contribution_margin_ratio=round(contribution_margin_ratio, 4),
    )
