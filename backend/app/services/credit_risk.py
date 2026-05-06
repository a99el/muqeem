from app.engines.credit_risk import AltmanInput, AltmanModelType, calculate_altman_z_score
from app.schemas.credit_risk import (
    AltmanRatios,
    AltmanZone,
    AltmanZScoreRequest,
    AltmanZScoreResponse,
)


def score_altman_z(payload: AltmanZScoreRequest) -> AltmanZScoreResponse:
    result = calculate_altman_z_score(
        AltmanInput(
            model=AltmanModelType(payload.model),
            working_capital=payload.working_capital,
            total_assets=payload.total_assets,
            retained_earnings=payload.retained_earnings,
            ebit=payload.ebit,
            market_value_equity=payload.market_value_equity,
            book_value_equity=payload.book_value_equity,
            total_liabilities=payload.total_liabilities,
            sales=payload.sales,
        )
    )

    return AltmanZScoreResponse(
        model=payload.model,
        z_score=result.z_score,
        zone=AltmanZone(result.zone),
        interpretation=result.interpretation,
        ratios=AltmanRatios(**result.ratios),
    )
