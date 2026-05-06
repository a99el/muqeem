from app.engines.islamic_finance import diminishing_musharakah, murabaha_schedule
from app.schemas.islamic import (
    DiminishingMusharakahRequest,
    IslamicFinanceData,
    MurabahaData,
    MurabahaRequest,
)


def calculate_murabaha(payload: MurabahaRequest) -> MurabahaData:
    return MurabahaData(
        **murabaha_schedule(
            payload.asset_cost,
            payload.profit_rate,
            payload.n_periods,
            payload.period_type,
        )
    )


def calculate_diminishing_musharakah(
    payload: DiminishingMusharakahRequest,
) -> IslamicFinanceData:
    return IslamicFinanceData(
        **diminishing_musharakah(
            payload.property_value,
            payload.client_share_pct,
            payload.rental_yield_annual,
            payload.n_periods,
        )
    )
