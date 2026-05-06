from app.engines.feasibility import (
    discounted_payback,
    irr,
    npv,
    payback_period,
    profitability_index,
)
from app.schemas.feasibility import (
    DiscountedCashFlowRequest,
    FeasibilityFullData,
    IRRData,
    NPVData,
    PaybackData,
)


def calculate_npv(payload: DiscountedCashFlowRequest) -> NPVData:
    npv_value = npv(payload.discount_rate, payload.cash_flows)
    return NPVData(
        npv=npv_value,
        verdict="viable" if npv_value > 0 else "not_viable",
        profitability_index=profitability_index(npv_value, payload.cash_flows[0]),
    )


def calculate_irr(payload: DiscountedCashFlowRequest) -> IRRData:
    return IRRData(irr=irr(payload.cash_flows))


def calculate_payback(payload: DiscountedCashFlowRequest) -> PaybackData:
    return PaybackData(
        payback_period=payback_period(payload.cash_flows),
        discounted_payback=discounted_payback(payload.discount_rate, payload.cash_flows),
    )


def calculate_full_feasibility(payload: DiscountedCashFlowRequest) -> FeasibilityFullData:
    npv_data = calculate_npv(payload)
    irr_data = calculate_irr(payload)
    payback_data = calculate_payback(payload)
    if payback_data.discounted_payback is None:
        raise ValueError("Discounted payback could not be calculated.")
    return FeasibilityFullData(
        npv=npv_data.npv,
        verdict=npv_data.verdict,
        profitability_index=npv_data.profitability_index,
        irr=irr_data.irr,
        payback_period=payback_data.payback_period,
        discounted_payback=payback_data.discounted_payback,
    )
