import pytest

from app.engines.project_mgmt import (
    pert_expected_time,
    pert_std_dev,
    pert_variance,
    project_completion_probability,
)


def test_project_management_known_values() -> None:
    assert pert_expected_time(2, 4, 12) == 5.0
    assert pert_expected_time(1, 3, 5) == pytest.approx(3.0)
    assert pert_variance(2, 12) == pytest.approx(2.7778, abs=0.001)
    assert pert_std_dev(2, 12) == pytest.approx(1.6667, abs=0.001)


def test_project_completion_probability_known_value() -> None:
    result = project_completion_probability(15, 12, 4)

    assert result["z_score"] == 1.5
    assert result["probability"] == 0.9332
    assert result["probability_pct"] == 93.3193


def test_project_completion_probability_zero_variance_on_time() -> None:
    assert project_completion_probability(12, 12, 0) == {
        "z_score": float("inf"),
        "probability": 1.0,
        "probability_pct": 100.0,
    }


def test_project_completion_probability_zero_variance_late() -> None:
    assert project_completion_probability(10, 12, 0) == {
        "z_score": float("-inf"),
        "probability": 0.0,
        "probability_pct": 0.0,
    }


@pytest.mark.parametrize(
    ("optimistic", "most_likely", "pessimistic", "expected"),
    [
        (2, 4, 12, 5.0),
        (1, 3, 5, 3.0),
        (3, 6, 9, 6.0),
        (0, 2, 8, 2.6667),
        (5, 5, 5, 5.0),
    ],
)
def test_pert_expected_time_parametrized(
    optimistic: float,
    most_likely: float,
    pessimistic: float,
    expected: float,
) -> None:
    assert pert_expected_time(optimistic, most_likely, pessimistic) == expected


@pytest.mark.parametrize(
    ("fn", "args"),
    [
        (pert_expected_time, (2, 1, 12)),
        (pert_expected_time, (2, 13, 12)),
        (pert_expected_time, (12, 4, 2)),
        (pert_expected_time, (-1, 4, 12)),
        (pert_variance, (12, 2)),
        (pert_std_dev, (-1, 12)),
        (project_completion_probability, (15, 12, -1)),
        (project_completion_probability, (float("inf"), 12, 4)),
    ],
)
def test_project_management_raises_for_invalid_inputs(
    fn: object,
    args: tuple[object, ...],
) -> None:
    with pytest.raises(ValueError):
        fn(*args)  # type: ignore[operator]

