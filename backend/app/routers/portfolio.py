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
    PortfolioProjectUpdate,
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


@router.get(
    "/project/{project_id}",
    response_model=PortfolioProjectResponse,
    summary="Get details for a single portfolio project"
)
def get_single_project(project_id: str) -> PortfolioProjectResponse:
    """Retrieve details for a single portfolio case study by ID."""
    proj = supabase_service.get_portfolio_project_by_id(project_id)
    if not proj:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Portfolio project '{project_id}' not found."
        )
    return PortfolioProjectResponse(**proj)


@router.post(
    "",
    response_model=PortfolioProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new case study with 384d vector embedding"
)
def add_portfolio_project(project: PortfolioProjectCreate) -> PortfolioProjectResponse:
    """Creates a case study and automatically computes its 384d vector embedding."""
    try:
        achievements_data = [
            a.dict() if hasattr(a, "dict") else a for a in (project.achievements or [])
        ]
        # Build semantic text representation for vectorization
        proj_dict = project.dict()
        proj_dict["achievements"] = achievements_data
        text = embedding_service.build_project_text(**proj_dict)
        embedding = embedding_service.generate_embedding(text)
        created = supabase_service.create_portfolio_project(project.dict(), embedding)
        return PortfolioProjectResponse(**created)
    except Exception as e:
        logger.error(f"Error creating portfolio project: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create portfolio project: {str(e)}"
        )


@router.put(
    "/{project_id}",
    response_model=PortfolioProjectResponse,
    summary="Update an existing portfolio project"
)
def update_project(project_id: str, updates: PortfolioProjectUpdate) -> PortfolioProjectResponse:
    """Updates an existing case study and re-generates its 384d vector embedding."""
    existing = supabase_service.get_portfolio_project_by_id(project_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Project with ID '{project_id}' not found."
        )

    try:
        update_dict = updates.dict(exclude_unset=True)
        merged = {**existing, **update_dict}

        achievements_data = [
            a.dict() if hasattr(a, "dict") else a for a in (merged.get("achievements") or [])
        ]
        merged["achievements"] = achievements_data
        # Re-compute vector embedding with updated attributes
        text = embedding_service.build_project_text(**merged)
        new_embedding = embedding_service.generate_embedding(text)
        updated = supabase_service.update_portfolio_project(project_id, update_dict, new_embedding)
        if not updated:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Update operation failed."
            )
        return PortfolioProjectResponse(**updated)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating portfolio project {project_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update portfolio project: {str(e)}"
        )


@router.delete(
    "/{project_id}",
    summary="Delete a portfolio project"
)
def delete_project(project_id: str) -> Dict[str, str]:
    """Deletes a portfolio project from Supabase and local cache."""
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

