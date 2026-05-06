from pydantic import BaseModel, ConfigDict, field_validator


class CAPMRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    risk_free_rate: float
    beta: float
    market_return: float


class CAPMData(BaseModel):
    expected_return: float


class SharpeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portfolio_return: float
    risk_free_rate: float
    std_dev: float

    @field_validator("std_dev")
    @classmethod
    def validate_std_dev(cls, value: float) -> float:
        if value == 0:
            raise ValueError("std_dev cannot be zero.")
        return value


class SharpeData(BaseModel):
    sharpe_ratio: float


class TreynorRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    portfolio_return: float
    risk_free_rate: float
    beta: float

    @field_validator("beta")
    @classmethod
    def validate_beta(cls, value: float) -> float:
        if value == 0:
            raise ValueError("beta cannot be zero.")
        return value


class TreynorData(BaseModel):
    treynor_ratio: float


class PortfolioRequest(SharpeRequest):
    beta: float
    market_return: float

    @field_validator("beta")
    @classmethod
    def validate_portfolio_beta(cls, value: float) -> float:
        if value == 0:
            raise ValueError("beta cannot be zero.")
        return value


class PortfolioData(CAPMData, SharpeData, TreynorData):
    jensen_alpha: float
