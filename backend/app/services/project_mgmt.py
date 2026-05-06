from app.engines.project_mgmt import (
    pert_expected_time,
    pert_std_dev,
    pert_variance,
    project_completion_probability,
)
from app.schemas.project_mgmt import PERTActivityData, PERTData, PERTRequest


def calculate_pert(payload: PERTRequest) -> PERTData:
    activities = [
        PERTActivityData(
            id=activity.id,
            expected_time=pert_expected_time(
                activity.optimistic,
                activity.most_likely,
                activity.pessimistic,
            ),
            variance=pert_variance(activity.optimistic, activity.pessimistic),
            std_dev=pert_std_dev(activity.optimistic, activity.pessimistic),
        )
        for activity in payload.activities
    ]
    critical_path_time = round(sum(activity.expected_time for activity in activities), 4)
    critical_path_variance = round(sum(activity.variance for activity in activities), 4)
    probability = None
    if payload.target_completion_time is not None:
        probability = project_completion_probability(
            payload.target_completion_time,
            critical_path_time,
            critical_path_variance,
        )
    return PERTData(
        activities=activities,
        critical_path_time=critical_path_time,
        critical_path_variance=critical_path_variance,
        completion_probability=probability,
    )
