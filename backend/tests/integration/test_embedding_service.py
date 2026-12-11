from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models.document import Document
from app.models.organization import Organization
from app.models.usage_log import UsageLog
from app.rag.embeddings import embedding_engine
from app.services.embedding_service import (
    DocumentNotFoundError,
    DocumentProcessingError,
    EmbeddingGenerationError,
    embedding_service,
)
from app.services.knowledge_service import (
    knowledge_service,
)


@pytest.fixture
def mock_embeddings(monkeypatch):

    async def generate(texts):

        return [[0.1] * 1536 for _ in texts]

    mock = AsyncMock(side_effect=generate)

    monkeypatch.setattr(
        embedding_engine,
        "embed_documents",
        mock,
    )

    return mock


@pytest.mark.asyncio
async def test_process_document(
    db,
    organization,
    mock_embeddings,
):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"TokenOps AI policy. " * 100,
    )

    result = await embedding_service.process_document(
        db=db,
        organization_id=organization.id,
        document_id=document.id,
    )

    assert result.status == "ready"

    chunks = await knowledge_service.get_document_chunks(
        db=db,
        organization_id=organization.id,
        document_id=document.id,
    )

    assert all(
        chunk.embedding is not None and len(chunk.embedding) == 1536 for chunk in chunks
    )


@pytest.mark.asyncio
async def test_ready_document_not_reembedded(
    db,
    organization,
    mock_embeddings,
):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"AI policy.",
    )

    for _ in range(2):
        await embedding_service.process_document(
            db=db,
            organization_id=organization.id,
            document_id=document.id,
        )

    mock_embeddings.assert_awaited_once()


@pytest.mark.asyncio
async def test_embedding_usage_logged(
    db,
    organization,
    mock_embeddings,
):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"AI policy.",
    )

    await embedding_service.process_document(
        db=db,
        organization_id=organization.id,
        document_id=document.id,
    )

    result = await db.execute(
        select(UsageLog).where(
            UsageLog.organization_id == organization.id,
            UsageLog.routing_reason == "document_embedding",
        )
    )

    logs = result.scalars().all()

    assert len(logs) == 1

    assert logs[0].provider == "openai"

    assert logs[0].prompt_tokens > 0

    assert logs[0].completion_tokens == 0

    assert logs[0].cost_usd is not None


@pytest.mark.asyncio
async def test_embedding_failure(
    db,
    organization,
    monkeypatch,
):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"AI policy.",
    )

    document_id = document.id
    organization_id = organization.id

    monkeypatch.setattr(
        embedding_engine,
        "embed_documents",
        AsyncMock(side_effect=RuntimeError("Provider unavailable")),
    )

    with pytest.raises(EmbeddingGenerationError):
        await embedding_service.process_document(
            db=db,
            organization_id=organization_id,
            document_id=document_id,
        )

    result = await embedding_service.get_document(
        db,
        organization_id,
        document_id,
    )

    assert result.status == "failed"

    assert result.error_message is not None


@pytest.mark.asyncio
async def test_cross_tenant_embedding_rejected(
    db,
    organization,
    mock_embeddings,
):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="private.txt",
        content=b"Confidential AI policy.",
    )

    another_org = Organization(
        name="Another Organization",
        slug=f"another-{uuid4().hex[:8]}",
        is_active=True,
    )

    db.add(another_org)

    await db.commit()

    with pytest.raises(DocumentNotFoundError):
        await embedding_service.process_document(
            db=db,
            organization_id=another_org.id,
            document_id=document.id,
        )

    mock_embeddings.assert_not_awaited()


@pytest.mark.asyncio
async def test_processing_document_rejected(
    db,
    organization,
    mock_embeddings,
):

    document = Document(
        organization_id=organization.id,
        filename="policy.txt",
        content_type="text/plain",
        file_size_bytes=100,
        status="processing",
        chunk_count=1,
    )

    db.add(document)

    await db.commit()

    with pytest.raises(DocumentProcessingError):
        await embedding_service.process_document(
            db=db,
            organization_id=organization.id,
            document_id=document.id,
        )

    mock_embeddings.assert_not_awaited()


@pytest.mark.asyncio
async def test_retry_remaining_chunks(
    db,
    organization,
    monkeypatch,
    mock_embeddings,
):

    monkeypatch.setattr(
        settings,
        "RAG_EMBEDDING_BATCH_SIZE",
        1,
    )

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"TokenOps AI policy. " * 100,
    )

    document_id = document.id
    organization_id = organization.id

    total_chunks = document.chunk_count

    assert total_chunks > 1

    mock_embeddings.side_effect = [
        [[0.1] * 1536],
        RuntimeError("Provider unavailable"),
    ]

    with pytest.raises(EmbeddingGenerationError):
        await embedding_service.process_document(
            db=db,
            organization_id=organization_id,
            document_id=document_id,
        )

    chunks = await knowledge_service.get_document_chunks(
        db=db,
        organization_id=organization_id,
        document_id=document_id,
    )

    assert sum(chunk.embedding is not None for chunk in chunks) == 1

    mock_embeddings.reset_mock()

    async def generate(texts):

        return [[0.1] * 1536 for _ in texts]

    mock_embeddings.side_effect = generate

    result = await embedding_service.process_document(
        db=db,
        organization_id=organization_id,
        document_id=document_id,
    )

    assert result.status == "ready"

    assert mock_embeddings.await_count == total_chunks - 1
