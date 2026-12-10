

from pydantic import BaseModel, Field



class SystemHealthResponse(BaseModel):
    """Response schema for the /api/health endpoint."""
    status: str = Field(..., description="Overall system status")
    database_connected: bool = Field(
        ..., description="Whether PostgreSQL is reachable"
    )
    database_url_configured: bool = Field(
        ..., description="Whether DATABASE_URL is set in environment"
    )
    hf_token_configured: bool = Field(
        ..., description="Whether HF_TOKEN is set in environment"
    )
    embedding_model: str = Field(..., description="Active embedding model name")
    generation_model: str = Field(..., description="Active LLM generation model name")
    total_profiles_loaded: int = Field(
        ..., description="Number of profiles currently in storage"
    )
    timestamp: str = Field(..., description="UTC timestamp of this health check")
