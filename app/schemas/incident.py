from pydantic import BaseModel, ConfigDict, Field


class IncidentReport(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cause: str = Field(
        min_length=10,
        max_length=1200,
    )

    confidence: float = Field(
        ge=0,
        le=1,
    )

    evidence: list[str] = Field(
        min_length=1,
        max_length=8,
    )

    suggested_actions: list[str] = Field(
        min_length=1,
        max_length=8,
    )
