from app.engines.financial_markets import capm, jensen_alpha, sharpe_ratio, treynor_ratio
from app.schemas.financial_markets import (
    CAPMData,
    CAPMRequest,
    PortfolioData,
    PortfolioRequest,
    SharpeData,
    SharpeRequest,
    TreynorData,
    TreynorRequest,
)


def calculate_capm(payload: CAPMRequest) -> CAPMData:
    return CAPMData(
        expected_return=capm(payload.risk_free_rate, payload.beta, payload.market_return)
    )


def calculate_sharpe(payload: SharpeRequest) -> SharpeData:
    return SharpeData(
        sharpe_ratio=sharpe_ratio(
            payload.portfolio_return,
            payload.risk_free_rate,
            payload.std_dev,
        )
    )


def calculate_treynor(payload: TreynorRequest) -> TreynorData:
    return TreynorData(
        treynor_ratio=treynor_ratio(
            payload.portfolio_return,
            payload.risk_free_rate,
            payload.beta,
        )
    )


def calculate_portfolio(payload: PortfolioRequest) -> PortfolioData:
    return PortfolioData(
        expected_return=capm(payload.risk_free_rate, payload.beta, payload.market_return),
        sharpe_ratio=sharpe_ratio(
            payload.portfolio_return,
            payload.risk_free_rate,
            payload.std_dev,
        ),
        treynor_ratio=treynor_ratio(
            payload.portfolio_return,
            payload.risk_free_rate,
            payload.beta,
        ),
        jensen_alpha=jensen_alpha(
            payload.portfolio_return,
            payload.risk_free_rate,
            payload.beta,
            payload.market_return,
        ),
    )
