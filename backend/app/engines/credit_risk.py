from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum


class AltmanModelType(StrEnum):
    PUBLIC_MANUFACTURING = "public_manufacturing"
    PRIVATE_MANUFACTURING = "private_manufacturing"


class AltmanRiskZone(StrEnum):
    SAFE = "safe_zone"
    GREY = "grey_zone"
    DISTRESS = "distress_zone"


@dataclass(frozen=True)
class AltmanInput:
    model: AltmanModelType
    working_capital: Decimal
    total_assets: Decimal
    retained_earnings: Decimal
    ebit: Decimal
    total_liabilities: Decimal
    sales: Decimal
    market_value_equity: Decimal | None = None
    book_value_equity: Decimal | None = None


@dataclass(frozen=True)
class AltmanResult:
    model: AltmanModelType
    z_score: Decimal
    zone: AltmanRiskZone
    interpretation: str
    ratios: dict[str, Decimal]


FOUR_PLACES = Decimal("0.0001")
SIX_PLACES = Decimal("0.000001")


def calculate_altman_z_score(payload: AltmanInput) -> AltmanResult:
    """Calculate Altman Z-Score using original public or revised private coefficients."""
    _validate_positive(payload.total_assets, "total_assets")
    _validate_positive(payload.total_liabilities, "total_liabilities")

    x1 = payload.working_capital / payload.total_assets
    x2 = payload.retained_earnings / payload.total_assets
    x3 = payload.ebit / payload.total_assets
    x5 = payload.sales / payload.total_assets

    if payload.model == AltmanModelType.PUBLIC_MANUFACTURING:
        equity = _required_positive(payload.market_value_equity, "market_value_equity")
        x4 = equity / payload.total_liabilities
        z_score = (
            Decimal("1.2") * x1
            + Decimal("1.4") * x2
            + Decimal("3.3") * x3
            + Decimal("0.6") * x4
            + x5
        )
        zone, interpretation = _classify_public(z_score)
    elif payload.model == AltmanModelType.PRIVATE_MANUFACTURING:
        equity = _required_positive(payload.book_value_equity, "book_value_equity")
        x4 = equity / payload.total_liabilities
        z_score = (
            Decimal("0.717") * x1
            + Decimal("0.847") * x2
            + Decimal("3.107") * x3
            + Decimal("0.420") * x4
            + Decimal("0.998") * x5
        )
        zone, interpretation = _classify_private(z_score)
    else:
        raise ValueError(f"Unsupported Altman model: {payload.model}")

    ratios = {
        "working_capital_to_total_assets": _round_decimal(x1, SIX_PLACES),
        "retained_earnings_to_total_assets": _round_decimal(x2, SIX_PLACES),
        "ebit_to_total_assets": _round_decimal(x3, SIX_PLACES),
        "equity_to_total_liabilities": _round_decimal(x4, SIX_PLACES),
        "sales_to_total_assets": _round_decimal(x5, SIX_PLACES),
    }

    return AltmanResult(
        model=payload.model,
        z_score=_round_decimal(z_score, FOUR_PLACES),
        zone=zone,
        interpretation=interpretation,
        ratios=ratios,
    )


def _classify_public(z_score: Decimal) -> tuple[AltmanRiskZone, str]:
    if z_score > Decimal("2.99"):
        return (
            AltmanRiskZone.SAFE,
            "Low bankruptcy-risk signal under the public manufacturing Altman model.",
        )
    if z_score >= Decimal("1.81"):
        return (
            AltmanRiskZone.GREY,
            "Indeterminate risk signal; further credit analysis is required.",
        )
    return (
        AltmanRiskZone.DISTRESS,
        "Elevated bankruptcy-risk signal under the public manufacturing Altman model.",
    )


def _classify_private(z_score: Decimal) -> tuple[AltmanRiskZone, str]:
    if z_score > Decimal("2.90"):
        return (
            AltmanRiskZone.SAFE,
            "Low bankruptcy-risk signal under the private manufacturing Altman model.",
        )
    if z_score >= Decimal("1.23"):
        return (
            AltmanRiskZone.GREY,
            "Indeterminate risk signal; further credit analysis is required.",
        )
    return (
        AltmanRiskZone.DISTRESS,
        "Elevated bankruptcy-risk signal under the private manufacturing Altman model.",
    )


def _required_positive(value: Decimal | None, field_name: str) -> Decimal:
    if value is None:
        raise ValueError(f"{field_name} is required.")
    _validate_positive(value, field_name)
    return value


def _validate_positive(value: Decimal, field_name: str) -> None:
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")


def _round_decimal(value: Decimal, places: Decimal) -> Decimal:
    return value.quantize(places, rounding=ROUND_HALF_UP)
