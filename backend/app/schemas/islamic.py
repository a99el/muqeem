from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MurabahaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_cost: float = Field(..., gt=0)
    profit_rate: float = Field(..., ge=0)
    n_periods: int = Field(..., gt=0)
    period_type: str = Field(default="monthly", min_length=1)


class DiminishingMusharakahRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    property_value: float = Field(..., gt=0)
    client_share_pct: float = Field(..., ge=0, lt=1)
    rental_yield_annual: float = Field(..., ge=0)
    n_periods: int = Field(..., gt=0)


class IslamicFinanceData(BaseModel):
    model_config = ConfigDict(extra="allow")

    property_value: float | None = None
    schedule: list[dict[str, Any]]


class MurabahaData(IslamicFinanceData):
    asset_cost: float
    profit_rate_pct: float
    total_selling_price: float
    total_profit: float
    installment_amount: float
    n_periods: int
    period_type: str
