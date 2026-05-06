from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator


class BreakEvenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fixed_costs: float = Field(..., ge=0)
    price: float = Field(..., gt=0)
    variable_cost: float = Field(..., ge=0)

    @field_validator("variable_cost")
    @classmethod
    def validate_positive_contribution_margin(
        cls,
        value: float,
        info: ValidationInfo,
    ) -> float:
        price = info.data.get("price")
        if isinstance(price, int | float) and value >= price:
            raise ValueError("variable_cost must be less than price.")
        return value


class BreakEvenData(BaseModel):
    break_even_units: float
    break_even_revenue: float
    contribution_margin: float
    contribution_margin_ratio: float


class MaterialVarianceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_qty: float = Field(..., ge=0)
    actual_price: float = Field(..., ge=0)
    std_price: float = Field(..., ge=0)
    std_qty: float = Field(..., ge=0)


class MaterialVarianceData(BaseModel):
    material_price_variance: float
    material_quantity_variance: float


class LaborVarianceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actual_hours: float = Field(..., ge=0)
    actual_rate: float = Field(..., ge=0)
    std_rate: float = Field(..., ge=0)
    std_hours: float = Field(..., ge=0)


class LaborVarianceData(BaseModel):
    labor_rate_variance: float
    labor_efficiency_variance: float


class OverheadRateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    budgeted_overhead: float = Field(..., ge=0)
    budgeted_activity: float = Field(..., gt=0)


class OverheadRateData(BaseModel):
    predetermined_overhead_rate: float


class FullCVPRequest(BreakEvenRequest):
    actual_units: float = Field(..., ge=0)


class FullCVPData(BreakEvenData):
    actual_sales: float
    margin_of_safety: float
    margin_of_safety_pct: float
    degree_of_operating_leverage: float
