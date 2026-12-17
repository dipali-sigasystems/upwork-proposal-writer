from fastapi import APIRouter

from app.api.v1.endpoints import profiles, projects,job,matching,proposal


api_router = APIRouter()

api_router.include_router(profiles.router)


api_router.include_router(projects.router)
api_router.include_router(job.router)
api_router.include_router(matching.router)
api_router.include_router(proposal.router)