from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ApiErrorDetails(BaseModel):
    """Details of an API error response."""
    code: str
    message: str
    details: Optional[Any] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    request_id: str


class ErrorResponse(BaseModel):
    """Standard API error response wrapper."""
    error: ApiErrorDetails


class UploadResponse(BaseModel):
    """Response model for a successful file upload."""
    file_id: UUID
    filename: str
    period: str
    operations_count: int
    status: str = "success"


class FileMetadata(BaseModel):
    """Metadata for a source file."""
    file_id: UUID
    filename: str
    source_type: str
    period: str
    version: int
    imported_at: datetime
    status: str
    operations_count: int

