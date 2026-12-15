# """
# Main FastAPI Application Entrypoint.

# Initializes middleware, global exception handlers, and mounts API routers
# for Profiles, Semantic Matching, and Proposal Generation.
# """

# import sys
# from pathlib import Path

# # Ensure backend root is always in sys.path so 'app' imports work from any working directory
# _backend_root = str(Path(__file__).resolve().parent.parent)
# if _backend_root not in sys.path:
#     sys.path.insert(0, _backend_root)

# from fastapi import FastAPI, Request, status
# from fastapi.responses import JSONResponse
# from fastapi.middleware.cors import CORSMiddleware
# from datetime import datetime
# import logging

# from app.core.config import settings
# # from app.core.database import is_supabase_configured, get_supabase
# from app.services import supabase_service
# from app.core.database import engine
# from app.api import profiles, matcher, proposal, portfolio, evaluator
# from app.schemas.health import SystemHealthResponse

# # Configure root logging
# logging.basicConfig(
#     level=logging.INFO,
#     format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
# )
# logger = logging.getLogger("upwork_writer")

# app = FastAPI(
#     title="Upwork AI Matcher & Proposal Studio API",
#     description=(
#         "Full-Stack Python & React engine for storing freelancer profiles, "
#         "vectorizing credentials with Hugging Face models into Supabase pgvector, "
#         "and generating high-converting Upwork proposals."
#     ),
#     version="1.0.0",
#     docs_url="/docs",
#     redoc_url="/redoc"
# )

# # Enable CORS for frontend clients (React / Vite)
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )


# @app.exception_handler(Exception)
# async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
#     """Catches unhandled exceptions and returns a structured JSON payload."""
#     logger.exception(f"Unhandled error processing {request.method} {request.url.path}: {exc}")
#     return JSONResponse(
#         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#         content={
#             "error": True,
#             "message": "Internal server error occurred.",
#             "detail": str(exc),
#             "timestamp": datetime.utcnow().isoformat(),
#             "path": request.url.path
#         }
#     )


# # Register modular routers
# app.include_router(profiles.router)
# app.include_router(matcher.router)
# app.include_router(proposal.router)
# app.include_router(portfolio.router)
# app.include_router(evaluator.router)


# @app.get(
#     "/api/health",
#     response_model=SystemHealthResponse,
#     tags=["System"],
#     summary="Health check & connectivity status"
# )
# # def health_check() -> SystemHealthResponse:
# #     """Returns runtime connectivity status for Supabase and Hugging Face."""
# #     profile_count = len(supabase_service.list_profiles())
# #     supabase_ok = supabase_service.is_supabase_live()
# #     return SystemHealthResponse(
# #         status="healthy",
# #         supabase_connected=supabase_ok,
# #         supabase_url_configured=bool(settings.SUPABASE_URL),
# #         hf_token_configured=bool(settings.HF_TOKEN),
# #         embedding_model=settings.EMBEDDING_MODEL_NAME,
# #         generation_model=settings.HF_GENERATION_MODEL,
# #         total_profiles_loaded=profile_count,
# #         timestamp=datetime.utcnow().isoformat()
# #     )

# def health_check() -> SystemHealthResponse:
#     """Returns runtime connectivity status for PostgreSQL and Hugging Face."""
#     profile_count = len(supabase_service.list_profiles())
#     database_ok = supabase_service.is_database_live()

#     return SystemHealthResponse(
#         status="healthy" if database_ok else "unhealthy",
#         database_connected=database_ok,
#         database_url_configured=bool(settings.DATABASE_URL),
#         hf_token_configured=bool(settings.HF_TOKEN),
#         embedding_model=settings.EMBEDDING_MODEL_NAME,
#         generation_model=settings.HF_GENERATION_MODEL,
#         total_profiles_loaded=profile_count,
#         timestamp=datetime.utcnow().isoformat()
#     )



# if __name__ == "__main__":
#     import uvicorn
#     logger.info(f"Starting server on {settings.HOST}:{settings.PORT}")
#     uvicorn.run("app.main:app", host=settings.HOST, port=settings.PORT, reload=True)
from contextlib import asynccontextmanager

from fastapi import FastAPI

import app.models

from app.api.v1.router import api_router
from app.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI):

    yield

    await engine.dispose()


app = FastAPI(
    title="Upwork Proposal Writer API",
    description="Manage Upwork profiles",
    version="1.0.0",
    lifespan=lifespan
)


app.include_router(
    api_router,
    prefix="/api/v1"
)


@app.get("/")
async def root():

    return {
        "message": "Upwork Proposal Writer API is running"
    }