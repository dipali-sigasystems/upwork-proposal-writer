
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TimestampSchema(BaseSchema):
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class MessageResponse(BaseSchema):
    message: str
    success: bool = True


class PaginatedResponse(BaseSchema):
    total: int
    page: int
    page_size: int
    total_pages: int
