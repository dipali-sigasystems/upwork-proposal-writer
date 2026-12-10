from typing import List, Optional, Literal

from pydantic import BaseModel, Field, field_validator



class FollowUpGenerateRequest(BaseModel):
    """Payload to generate 48-hour and 5-day follow-up messages."""
    profile_id: str = Field(..., description="UUID of the freelancer profile")
    job_title: str = Field(..., min_length=3, max_length=200, description="Job title")
    job_description: str = Field(..., min_length=10, description="Full job requirements")
    original_proposal: Optional[str] = Field(default="", description="The original proposal text sent to client")
    client_name: Optional[str] = Field(default="", description="Client name if known")
    communication_history: Optional[str] = Field(
        default="",
        description="Previous messages or replies exchanged with the client",
    )
    has_client_reply: bool = Field(
        default=False,
        description="Whether the client has already replied to the proposal or prior message",
    )

    @field_validator("profile_id", "job_title", "job_description")
    @classmethod
    def reject_blank_required_fields(cls, v: str, info) -> str:
        cleaned = (v or "").strip()
        if not cleaned:
            raise ValueError(f"{info.field_name} cannot be blank.")
        if info.field_name == "job_title" and len(cleaned) < 3:
            raise ValueError("job_title must be at least 3 characters.")
        if info.field_name == "job_description" and len(cleaned) < 10:
            raise ValueError("job_description must be at least 10 characters.")
        return cleaned


class FollowUpMessage(BaseModel):
    """Schema representing an individual automated follow-up message."""
    timing_type: Literal["48_hour", "5_day"] = Field(..., description="Timing of the message")
    timing_label: str = Field(..., description="Human-readable timing label")
    subject_hint: str = Field(..., description="Suggested subject or opening trigger")
    message: str = Field(..., description="Complete ready-to-paste follow-up text")
    strategy_note: str = Field(..., description="Strategic explanation for this message")
    key_talking_points: List[str] = Field(default_factory=list, description="Key value-add points included")


class FollowUpGenerateResponse(BaseModel):
    """Response containing the generated follow-up sequence."""
    job_title: str
    freelancer_name: str
    messages: List[FollowUpMessage] = Field(default_factory=list)
    ai_fallback: bool = Field(default=False, description="True if AI call failed and template draft was used")
    ai_error: Optional[str] = Field(default=None, description="Real AI error message when ai_fallback is True")
