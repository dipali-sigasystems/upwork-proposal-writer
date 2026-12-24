
"""Central API router for version 1."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    profiles,
    projects,
    job,
    matching,
    proposal,
    evaluator,
    skills
)

api_router = APIRouter()

# Profile endpoints
api_router.include_router(profiles.router)

# Project endpoints
api_router.include_router(projects.router)

# Job endpoints
api_router.include_router(job.router)

# Matching endpoints
api_router.include_router(matching.router)

# Proposal endpoints
api_router.include_router(proposal.router)

# Evaluation endpoints
api_router.include_router(evaluator.router)

#Skills endpoints
api_router.include_router(skills.router)

