from math import isfinite

FOUR_PLACES = 4


def capm(risk_free_rate: float, beta: float, market_return: float) -> float:
    """E(R) = Rf + beta * (Rm - Rf). Source: Sharpe (1964), Lintner (1965)."""
    _validate_finite(risk_free_rate, "risk_free_rate")
    _validate_finite(beta, "beta")
    _validate_finite(market_return, "market_return")
    return _round_float(risk_free_rate + beta * (market_return - risk_free_rate))


def sharpe_ratio(portfolio_return: float, risk_free_rate: float, std_dev: float) -> float:
    """Sharpe ratio = (Rp - Rf) / sigma_p. Source: Sharpe (1966)."""
    _validate_finite(portfolio_return, "portfolio_return")
    _validate_finite(risk_free_rate, "risk_free_rate")
    _validate_finite(std_dev, "std_dev")
    if std_dev == 0:
        raise ValueError("Standard deviation cannot be zero.")
    return _round_float((portfolio_return - risk_free_rate) / std_dev)


def treynor_ratio(portfolio_return: float, risk_free_rate: float, beta: float) -> float:
    """Treynor ratio = (Rp - Rf) / beta. Source: Treynor (1965)."""
    _validate_finite(portfolio_return, "portfolio_return")
    _validate_finite(risk_free_rate, "risk_free_rate")
    _validate_finite(beta, "beta")
    if beta == 0:
        raise ValueError("Beta cannot be zero.")
    return _round_float((portfolio_return - risk_free_rate) / beta)


def jensen_alpha(
    portfolio_return: float,
    risk_free_rate: float,
    beta: float,
    market_return: float,
) -> float:
    """Jensen alpha = Rp - [Rf + beta(Rm - Rf)]. Source: Jensen (1968)."""
    _validate_finite(portfolio_return, "portfolio_return")
    return _round_float(portfolio_return - capm(risk_free_rate, beta, market_return))


def beta_coefficient(covariance_asset_market: float, variance_market: float) -> float:
    """Beta = covariance(asset, market) / variance(market). Source: CAPM regression beta."""
    _validate_finite(covariance_asset_market, "covariance_asset_market")
    _validate_finite(variance_market, "variance_market")
    if variance_market == 0:
        raise ValueError("Market variance cannot be zero.")
    return _round_float(covariance_asset_market / variance_market)


def _validate_finite(value: float, field_name: str) -> None:
    """Validate that a numeric engine input is finite."""
    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite.")


def _round_float(value: float) -> float:
    """Round direct float engine outputs to four decimal places."""
    return round(value, FOUR_PLACES)
