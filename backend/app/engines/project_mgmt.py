from math import erf, isfinite, sqrt
from typing import Any

FOUR_PLACES = 4


def pert_expected_time(optimistic: float, most_likely: float, pessimistic: float) -> float:
    """PERT expected time = (O + 4M + P) / 6. Source: Malcolm et al. (1959)."""
    _validate_pert_inputs(optimistic, most_likely, pessimistic)
    return _round_float((optimistic + 4 * most_likely + pessimistic) / 6)


def pert_variance(optimistic: float, pessimistic: float) -> float:
    """PERT variance = ((P - O) / 6)^2. Source: Malcolm et al. (1959)."""
    _validate_ordered_pair(optimistic, pessimistic)
    return _round_float(((pessimistic - optimistic) / 6) ** 2)


def pert_std_dev(optimistic: float, pessimistic: float) -> float:
    """PERT standard deviation = (P - O) / 6. Source: Malcolm et al. (1959)."""
    _validate_ordered_pair(optimistic, pessimistic)
    return _round_float((pessimistic - optimistic) / 6)


def project_completion_probability(
    target_time: float,
    critical_path_time: float,
    critical_path_variance: float,
) -> dict[str, Any]:
    """Completion probability uses Z = (target - Te) / project sigma under normal PERT."""
    _validate_finite(target_time, "target_time")
    _validate_finite(critical_path_time, "critical_path_time")
    _validate_non_negative(critical_path_variance, "critical_path_variance")

    sigma = sqrt(critical_path_variance)
    if sigma == 0:
        probability = 1.0 if target_time >= critical_path_time else 0.0
        z_score = float("inf") if probability == 1.0 else float("-inf")
        return {
            "z_score": z_score,
            "probability": round(probability, FOUR_PLACES),
            "probability_pct": round(probability * 100, FOUR_PLACES),
        }

    z_score = (target_time - critical_path_time) / sigma
    probability = _normal_cdf(z_score)
    return {
        "z_score": _round_float(z_score),
        "probability": _round_float(probability),
        "probability_pct": _round_float(probability * 100),
    }


def _normal_cdf(z_score: float) -> float:
    """Compute standard normal CDF using the error function."""
    return 0.5 * (1 + erf(z_score / sqrt(2)))


def _validate_pert_inputs(optimistic: float, most_likely: float, pessimistic: float) -> None:
    """Validate PERT three-point estimate ordering."""
    _validate_ordered_pair(optimistic, pessimistic)
    _validate_finite(most_likely, "most_likely")
    if most_likely < optimistic or most_likely > pessimistic:
        raise ValueError("Most likely time must be between optimistic and pessimistic times.")


def _validate_ordered_pair(optimistic: float, pessimistic: float) -> None:
    """Validate optimistic and pessimistic time estimates."""
    _validate_non_negative(optimistic, "optimistic")
    _validate_non_negative(pessimistic, "pessimistic")
    if pessimistic < optimistic:
        raise ValueError("Pessimistic time must be greater than or equal to optimistic time.")


def _validate_non_negative(value: float, field_name: str) -> None:
    """Validate that a numeric input is finite and not negative."""
    _validate_finite(value, field_name)
    if value < 0:
        raise ValueError(f"{field_name} cannot be negative.")


def _validate_finite(value: float, field_name: str) -> None:
    """Validate that a numeric engine input is finite."""
    if not isfinite(value):
        raise ValueError(f"{field_name} must be finite.")


def _round_float(value: float) -> float:
    """Round direct float engine outputs to four decimal places."""
    return round(value, FOUR_PLACES)
