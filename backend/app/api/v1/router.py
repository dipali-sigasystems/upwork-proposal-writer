from fastapi import APIRouter

from app.api.v1.endpoints import profiles, portfolio


api_router = APIRouter()

api_router.include_router(profiles.router)


api_router.include_router(portfolio.router)