from decimal import Decimal
from enum import StrEnum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class AltmanModel(StrEnum):
    PUBLIC_MANUFACTURING = "public_manufacturing"
    PRIVATE_MANUFACTURING = "private_manufacturing"


class AltmanZone(StrEnum):
    SAFE = "safe_zone"
    GREY = "grey_zone"
    DISTRESS = "distress_zone"


Money = Decimal


class AltmanZScoreRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "model": "public_manufacturing",
                "working_capital": "1200000.00",
                "total_assets": "5000000.00",
                "retained_earnings": "900000.00",
                "ebit": "750000.00",
                "market_value_equity": "3200000.00",
                "book_value_equity": None,
                "total_liabilities": "2100000.00",
                "sales": "6800000.00",
            }
        },
    )

    model: AltmanModel = Field(..., description="Altman model variant to apply.")
    working_capital: Money = Field(..., description="Current assets minus current liabilities.")
    total_assets: Money = Field(..., gt=0, description="Total assets. Must be greater than zero.")
    retained_earnings: Money = Field(..., description="Accumulated retained earnings.")
    ebit: Money = Field(..., description="Earnings before interest and taxes.")
    market_value_equity: Money | None = Field(
        default=None,
        gt=0,
        description="Required for public manufacturing Altman Z-Score.",
    )
    book_value_equity: Money | None = Field(
        default=None,
        gt=0,
        description="Required for private manufacturing Altman Z-Score.",
    )
    total_liabilities: Money = Field(
        ...,
        gt=0,
        description="Total liabilities. Must be greater than zero.",
    )
    sales: Money = Field(..., ge=0, description="Net sales or revenue.")

    @model_validator(mode="after")
    def validate_model_specific_equity(self) -> Self:
        if self.model == AltmanModel.PUBLIC_MANUFACTURING and self.market_value_equity is None:
            raise ValueError("market_value_equity is required for public_manufacturing.")
        if self.model == AltmanModel.PRIVATE_MANUFACTURING and self.book_value_equity is None:
            raise ValueError("book_value_equity is required for private_manufacturing.")
        return self


class AltmanRatios(BaseModel):
    model_config = ConfigDict(frozen=True)

    working_capital_to_total_assets: Decimal
    retained_earnings_to_total_assets: Decimal
    ebit_to_total_assets: Decimal
    equity_to_total_liabilities: Decimal
    sales_to_total_assets: Decimal


class AltmanZScoreResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    model: AltmanModel
    z_score: Decimal = Field(..., description="Rounded Altman Z-Score.")
    zone: AltmanZone
    interpretation: str
    ratios: AltmanRatios
    retention_policy: str = "zero_data_retention"
