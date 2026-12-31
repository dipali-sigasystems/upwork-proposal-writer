
from uuid import UUID
from typing import Any

from pydantic import Field, ConfigDict, model_validator

from app.schemas.common import BaseSchema, TimestampSchema
from app.models.enums import MatchType, MatchFeedback


RequirementEvidence = str | dict[str, Any]


class MatchingCreate(BaseSchema):
    job_id: UUID
    match_type: MatchType

    profile_id: UUID | None = None
    project_id: UUID | None = None

    score: float = Field(..., ge=0, le=100)
    rank: int = Field(..., ge=1)

    score_breakdown: dict = Field(default_factory=dict)
    explanation: str | None = None

    matched_requirements: list[RequirementEvidence] = Field(
        default_factory=list
    )
    missing_requirements: list[RequirementEvidence] = Field(
        default_factory=list
    )

    @model_validator(mode="after")
    def validate_match_target(self):
        if self.match_type == MatchType.PROFILE:
            if self.profile_id is None or self.project_id is not None:
                raise ValueError(
                    "Profile match requires profile_id and must not include project_id."
                )

        elif self.match_type == MatchType.PROJECT:
            if self.project_id is None or self.profile_id is not None:
                raise ValueError(
                    "Project match requires project_id and must not include profile_id."
                )

        return self


class MatchingUpdate(BaseSchema):
    score: float | None = Field(default=None, ge=0, le=100)
    rank: int | None = Field(default=None, ge=1)

    score_breakdown: dict | None = None
    explanation: str | None = None

    matched_requirements: list[RequirementEvidence] | None = None
    missing_requirements: list[RequirementEvidence] | None = None

    feedback: MatchFeedback | None = None


class ProfileProjectMatchResponse(TimestampSchema):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    profile_match_id: UUID
    project_id: UUID

    score: float
    rank: int

    score_breakdown: dict
    explanation: str | None

    matched_requirements: list[RequirementEvidence]
    missing_requirements: list[RequirementEvidence]


class MatchingResponse(TimestampSchema):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    match_type: MatchType

    profile_id: UUID | None
    project_id: UUID | None

    score: float
    rank: int

    score_breakdown: dict
    explanation: str | None

    matched_requirements: list[RequirementEvidence]
    missing_requirements: list[RequirementEvidence]

    profile_project_matches: list[ProfileProjectMatchResponse] = Field(
        default_factory=list
    )

    feedback: MatchFeedback | None


class MatchingListResponse(BaseSchema):
    items: list[MatchingResponse]
    total: int


class ProfileMatchResponse(BaseSchema):
    profile_id: UUID
    score: float
    rank: int

    score_breakdown: dict = Field(default_factory=dict)
    explanation: str | None = None

    matched_requirements: list[RequirementEvidence] = Field(
        default_factory=list
    )
    missing_requirements: list[RequirementEvidence] = Field(
        default_factory=list
    )

    matching_projects: list[dict] = Field(default_factory=list)


class PortfolioMatchResponse(BaseSchema):
    project_id: UUID
    score: float
    rank: int

    score_breakdown: dict = Field(default_factory=dict)
    explanation: str | None = None

    matched_requirements: list[str] = Field(default_factory=list)
    missing_requirements: list[str] = Field(default_factory=list)
