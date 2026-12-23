
from uuid import UUID

from pydantic import Field, ConfigDict

from app.schemas.common import BaseSchema, TimestampSchema
from app.models.enums import ProposalStatus, ProposalTone


# Schema for creating a new proposal.
class ProposalCreate(BaseSchema):

    # Job and freelancer profile associated with the proposal.
    job_id: UUID
    profile_id: UUID

    # Proposal version number (starts from 1).
    version: int = Field(default=1, ge=1)

    # Complete proposal content.
    content: str = Field(..., min_length=20)

    # Opening sentence of the proposal.
    opening_hook: str | None = None

    # Writing tone of the proposal.
    tone: ProposalTone = ProposalTone.PROFESSIONAL

    # AI model used to generate the proposal.
    ai_model: str | None = None

    # Version of the AI prompt.
    prompt_version: str | None = None

    # AI generation settings stored as JSON.
    generation_parameters: dict | None = None

    # Optional proposal quality score.
    quality_score: float | None = Field(default=None, ge=0, le=100)

    # Additional notes added by the user.
    user_notes: str | None = None


# Schema for updating an existing proposal.
class ProposalUpdate(BaseSchema):

    # Updated proposal content.
    content: str | None = Field(default=None, min_length=20)

    # Updated opening sentence.
    opening_hook: str | None = None

    # Updated writing tone.
    tone: ProposalTone | None = None

    # Updated proposal status.
    status: ProposalStatus | None = None

    # Updated AI generation settings.
    generation_parameters: dict | None = None

    # Updated quality score.
    quality_score: float | None = Field(default=None, ge=0, le=100)

    # Updated user notes.
    user_notes: str | None = None


# Schema for returning proposal data.
class ProposalResponse(TimestampSchema):

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_id: UUID
    profile_id: UUID

    version: int
    content: str
    opening_hook: str | None

    tone: ProposalTone
    status: ProposalStatus

    ai_model: str | None
    prompt_version: str | None
    generation_parameters: dict | None

    quality_score: float | None
    user_notes: str | None


# Schema for returning multiple proposals.
class ProposalListResponse(BaseSchema):
    items: list[ProposalResponse]
    total: int
