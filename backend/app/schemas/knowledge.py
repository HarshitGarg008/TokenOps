from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DocumentStatus(StrEnum):
    PENDING = "pending"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


class DocumentResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID

    organization_id: UUID

    uploaded_by: UUID | None

    filename: str

    content_type: str

    file_size_bytes: int

    status: DocumentStatus

    chunk_count: int

    error_message: str | None

    created_at: datetime

    updated_at: datetime


class DocumentChunkResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: UUID

    document_id: UUID

    chunk_index: int

    content: str

    page_number: int | None

    created_at: datetime
