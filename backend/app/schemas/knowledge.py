from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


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


class RAGQueryRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=2000,
    )

    model: str | None = Field(
        default=None,
        max_length=100,
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=10,
    )


class SourceCitation(BaseModel):
    source_id: str
    document_id: UUID
    chunk_id: UUID
    filename: str

    page_number: int | None = None

    chunk_index: int
    content: str
    relevance_score: float


class RAGQueryResponse(BaseModel):
    request_id: UUID
    question: str
    answer: str

    sources: list[SourceCitation]
    cited_source_ids: list[str]

    retrieved_chunks: int

    requested_model: str | None = None
    actual_model: str | None = None

    embedding_tokens: int = 0
    generation_tokens: int = 0

    embedding_cost_usd: Decimal = Decimal(0)
    generation_cost_usd: Decimal | None = None
    total_cost_usd: Decimal | None = None

    latency_ms: int

    cache_hit: bool = False

    generation_prompt_tokens: int = 0
    generation_completion_tokens: int = 0
