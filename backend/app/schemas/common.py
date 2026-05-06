from pydantic import BaseModel, ConfigDict, Field


class ModuleCapability(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str = Field(..., examples=["npv"])
    name: str = Field(..., examples=["Net Present Value"])
    status: str = Field(..., examples=["planned"])


class ResponseMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    module: str
    computed_in_ms: int
    request_id: str
    api_version: str = "v1"


class APIEnvelope[DataT](BaseModel):
    model_config = ConfigDict(frozen=True)

    data: DataT
    meta: ResponseMeta


class ErrorDetail(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    field: str | None = None
    request_id: str
    docs: str


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    error: ErrorDetail
