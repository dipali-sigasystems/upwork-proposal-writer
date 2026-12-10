"""
Proposal Generator Router.

Synthesizes matched profile attributes and job requirements into an Upwork-ready
proposal with custom hook, problem solution, portfolio citations, and screening question answers.
"""

from fastapi import APIRouter, HTTPException, status
from app.schemas.proposal import (
    ProposalGenerateRequest,
    ProposalGenerateResponse,
    
    ProposalStrategyRequest,
    ProposalStrategyResponse,
    
)
from app.schemas.followup import FollowUpGenerateRequest, FollowUpGenerateResponse
from app.schemas.profile import ProfileBase

from app.services import supabase_service, proposal_service, followup_service, strategy_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/proposal", tags=["Proposal Generator"])


def _to_profile_base(fetched) -> ProfileBase:
    """Convert a fetched profile record into a ProfileBase payload for generators."""
    return ProfileBase(
        name=fetched.name,
        title=fetched.title,
        hourly_rate=fetched.hourly_rate,
        bio=fetched.bio,
        skills=fetched.skills,
        experience_summary=fetched.experience_summary or "",
        portfolio_items=fetched.portfolio_items or [],
        past_proposals=fetched.past_proposals or [],
        location=fetched.location or "",
        agency=fetched.agency or "",
        job_success_score=fetched.job_success_score or "",
        total_earnings=fetched.total_earnings or "",
        total_jobs=fetched.total_jobs or 0,
        total_hours=fetched.total_hours or "",
        response_time=fetched.response_time or "",
        languages=fetched.languages or [],
        working_style=fetched.working_style or [],
        badges=fetched.badges or [],
        education=fetched.education or [],
        certifications=fetched.certifications or [],
        work_history=fetched.work_history or [],
        testimonials=fetched.testimonials or [],
    )


@router.post(
    "/generate",
    response_model=ProposalGenerateResponse,
    summary="Generate a tailored Upwork proposal",
    description="Synthesizes candidate background with job specifications to generate an interview-winning Upwork cover letter."
)
def generate_proposal(req: ProposalGenerateRequest) -> ProposalGenerateResponse:
    """
    Synthesizes the selected profile's skills and case studies with the Upwork job description
    to produce a tailored Upwork proposal and screening question answers.
    """
    try:
        # Look up profile from storage by profile_id
        fetched = supabase_service.get_profile_by_id(req.profile_id)
        if not fetched:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Selected profile '{req.profile_id}' not found. Make sure profiles are loaded first."
            )

        profile_data = _to_profile_base(fetched)

        # Retrieve full portfolio projects for accurate evaluation & confidence scoring
        try:
            portfolio_projects = supabase_service.list_portfolio_projects(profile_id=req.profile_id)
        except Exception:
            portfolio_projects = []

        return proposal_service.generate_upwork_proposal(req, profile_data, portfolio_projects=portfolio_projects)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating proposal: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Proposal generation failed: {str(e)}"
        )


@router.post(
    "/followup",
    response_model=FollowUpGenerateResponse,
    summary="Generate 48-hour and 5-day Upwork follow-up messages",
    description="Synthesizes job context and candidate experience into non-needy, high-converting follow-up messages."
)
def generate_followup(req: FollowUpGenerateRequest) -> FollowUpGenerateResponse:
    """
    Produces personalized 48-hour (value-add architectural tip) and
    5-day (portfolio case study & soft bump) follow-up sequences.
    """
    try:
        fetched = supabase_service.get_profile_by_id(req.profile_id)
        if not fetched:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Selected profile '{req.profile_id}' not found."
            )

        profile_data = _to_profile_base(fetched)

        return followup_service.generate_followup_messages(req, profile_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating follow-ups: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Follow-up generation failed: {str(e)}"
        )


@router.post(
    "/strategy",
    response_model=ProposalStrategyResponse,
    summary="Generate proposal strategy recommendations",
    description="Analyzes job requirements and matching results to identify key highlights, strengths, portfolio projects, and the best approach.",
)
def generate_strategy(req: ProposalStrategyRequest) -> ProposalStrategyResponse:
    """Recommend how to approach the proposal based on job and profile match."""
    try:
        fetched = supabase_service.get_profile_by_id(req.profile_id)
        if not fetched:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Selected profile '{req.profile_id}' not found.",
            )

        freelancer_dict = fetched.dict() if hasattr(fetched, "dict") else dict(fetched)
        try:
            portfolio_projects = supabase_service.list_portfolio_projects(profile_id=req.profile_id)
        except Exception:
            portfolio_projects = []

        return strategy_service.generate_proposal_strategy(
            req=req,
            freelancer=freelancer_dict,
            portfolio_projects=portfolio_projects,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating proposal strategy: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Proposal strategy generation failed: {str(e)}",
        )
