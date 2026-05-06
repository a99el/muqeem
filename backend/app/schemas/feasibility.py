from pydantic import BaseModel, ConfigDict, Field, field_validator


class CashFlowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cash_flows: list[float] = Field(..., min_length=2)

    @field_validator("cash_flows")
    @classmethod
    def validate_initial_outlay(cls, value: list[float]) -> list[float]:
        if value[0] >= 0:
            raise ValueError("cash_flows[0] must be a negative initial outlay.")
        return value


class DiscountedCashFlowRequest(CashFlowRequest):
    discount_rate: float = Field(..., gt=-1)


class NPVData(BaseModel):
    npv: float
    verdict: str
    profitability_index: float


class IRRData(BaseModel):
    irr: float


class PaybackData(BaseModel):
    payback_period: float
    discounted_payback: float | None = None


class FeasibilityFullData(NPVData, IRRData, PaybackData):
    discounted_payback: float
