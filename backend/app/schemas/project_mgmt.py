from pydantic import BaseModel, ConfigDict, Field


class PERTActivityRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., min_length=1, max_length=64)
    optimistic: float = Field(..., ge=0)
    most_likely: float = Field(..., ge=0)
    pessimistic: float = Field(..., ge=0)


class PERTRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    activities: list[PERTActivityRequest] = Field(..., min_length=1)
    target_completion_time: float | None = Field(default=None, ge=0)


class PERTActivityData(BaseModel):
    id: str
    expected_time: float
    variance: float
    std_dev: float


class PERTData(BaseModel):
    activities: list[PERTActivityData]
    critical_path_time: float
    critical_path_variance: float
    completion_probability: dict[str, float] | None = None

