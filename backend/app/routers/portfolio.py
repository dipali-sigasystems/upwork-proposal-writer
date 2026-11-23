"""
Portfolio Projects & Case Studies API Router.

Provides endpoints to manage granular case studies with measurable outcomes,
compute their 384d dense vector embeddings, and perform vector similarity search
against job descriptions using Supabase pgvector.
"""

from fastapi import APIRouter, HTTPException, status
from typing import List, Dict, Any, Optional
from app.models import (
    PortfolioProjectCreate,
    PortfolioProjectResponse,
    PortfolioMatchRequest
)
from app.services import supabase_service, embedding_service
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/portfolio", tags=["Portfolio & Case Studies"])


@router.get(
    "/{profile_id}",
    response_model=List[PortfolioProjectResponse],
    summary="List portfolio projects for a freelancer"
)
def get_portfolio_for_profile(profile_id: str) -> List[PortfolioProjectResponse]:
    """Retrieve all case studies for a specific freelancer."""
    try:
        projects = supabase_service.list_portfolio_projects(profile_id=profile_id)
        return [PortfolioProjectResponse(**p) for p in projects]
    except Exception as e:
        logger.error(f"Error fetching portfolio projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve portfolio projects from storage."
        )


@router.post(
    "",
    response_model=PortfolioProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new case study with 384d vector embedding"
)
def add_portfolio_project(project: PortfolioProjectCreate) -> PortfolioProjectResponse:
    """Creates a case study and automatically computes its 384d vector embedding."""
    try:
        # Build semantic text representation for vectorization
        text = embedding_service.build_project_text(
            title=project.title,
            problem_statement=project.problem_statement,
            solution_delivered=project.solution_delivered,
            measurable_outcome=project.measurable_outcome,
            tech_stack=project.tech_stack,
            client_industry=project.client_industry
        )
        embedding = embedding_service.generate_embedding(text)
        created = supabase_service.create_portfolio_project(project.dict(), embedding)
        return PortfolioProjectResponse(**created)
    except Exception as e:
        logger.error(f"Error creating portfolio project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create portfolio project: {str(e)}"
        )


@router.delete(
    "/{project_id}",
    summary="Delete a portfolio project"
)
def delete_project(project_id: str) -> Dict[str, str]:
    """Deletes a portfolio project from Supabase."""
    success = supabase_service.delete_portfolio_project(project_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID '{project_id}' not found or deletion failed."
        )
    return {"status": "success", "message": f"Project '{project_id}' deleted."}


@router.post(
    "/match",
    response_model=List[Dict[str, Any]],
    summary="Match top portfolio case studies for an Upwork job"
)
def match_portfolio(req: PortfolioMatchRequest) -> List[Dict[str, Any]]:
    """Finds the most relevant portfolio case studies for an Upwork job description."""
    try:
        query_text = embedding_service.build_job_text(req.job_title, req.job_description)
        query_vector = embedding_service.generate_embedding(query_text)
        matches = supabase_service.search_matching_portfolio(
            query_embedding=query_vector,
            target_profile_id=req.profile_id,
            match_count=req.match_count
        )
        return matches
    except Exception as e:
        logger.error(f"Error matching portfolio projects: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Portfolio matching failed: {str(e)}"
        )

