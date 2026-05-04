from pydantic import BaseModel, ConfigDict, Field


class ModuleCapability(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str = Field(..., examples=["npv"])
    name: str = Field(..., examples=["Net Present Value"])
    status: str = Field(..., examples=["planned"])

