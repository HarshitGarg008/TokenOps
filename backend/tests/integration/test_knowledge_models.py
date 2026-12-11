from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.organization import Organization

EMBEDDING_DIMENSIONS = 1536


@pytest.fixture
def document_data(organization):

    return {
        "organization_id": organization.id,
        "filename": "ai_policy.pdf",
        "content_type": "application/pdf",
        "file_size_bytes": 2048,
    }


@pytest.mark.asyncio
async def test_create_document(
    db,
    document_data,
):

    document = Document(**document_data)

    db.add(document)

    await db.commit()
    await db.refresh(document)

    assert document.id is not None
    assert document.filename == "ai_policy.pdf"
    assert document.status == "pending"
    assert document.chunk_count == 0


@pytest.mark.asyncio
async def test_create_document_chunk(
    db,
    document_data,
):

    document = Document(**document_data)

    db.add(document)
    await db.flush()

    chunk = DocumentChunk(
        organization_id=document.organization_id,
        document_id=document.id,
        chunk_index=0,
        content="Redis is an in-memory database.",
        page_number=1,
    )

    db.add(chunk)

    await db.commit()
    await db.refresh(chunk)

    assert chunk.id is not None
    assert chunk.chunk_index == 0
    assert chunk.page_number == 1


@pytest.mark.asyncio
async def test_store_embedding(
    db,
    document_data,
):

    document = Document(**document_data)

    db.add(document)
    await db.flush()

    embedding = [0.1] * EMBEDDING_DIMENSIONS

    chunk = DocumentChunk(
        organization_id=document.organization_id,
        document_id=document.id,
        chunk_index=0,
        content="TokenOps AI usage policy.",
        embedding=embedding,
    )

    db.add(chunk)

    await db.commit()
    await db.refresh(chunk)

    assert chunk.embedding is not None
    assert len(chunk.embedding) == EMBEDDING_DIMENSIONS


@pytest.mark.asyncio
async def test_cross_tenant_chunk_rejected(
    db,
    document_data,
):

    document = Document(**document_data)

    another_org = Organization(
        name="Another Organization",
        slug=f"another-{uuid4().hex[:8]}",
        is_active=True,
    )

    db.add_all([document, another_org])

    await db.commit()

    chunk = DocumentChunk(
        organization_id=another_org.id,
        document_id=document.id,
        chunk_index=0,
        content="Invalid cross-tenant chunk.",
    )

    db.add(chunk)

    with pytest.raises(IntegrityError):
        await db.commit()

    await db.rollback()


@pytest.mark.asyncio
async def test_duplicate_chunk_index_rejected(
    db,
    document_data,
):

    document = Document(**document_data)

    db.add(document)
    await db.flush()

    chunks = [
        DocumentChunk(
            organization_id=document.organization_id,
            document_id=document.id,
            chunk_index=0,
            content="First chunk",
        ),
        DocumentChunk(
            organization_id=document.organization_id,
            document_id=document.id,
            chunk_index=0,
            content="Duplicate chunk",
        ),
    ]

    db.add_all(chunks)

    with pytest.raises(IntegrityError):
        await db.commit()

    await db.rollback()


@pytest.mark.asyncio
async def test_document_delete_cascades(
    db,
    document_data,
):

    document = Document(**document_data)

    db.add(document)
    await db.flush()

    document_id = document.id

    chunk = DocumentChunk(
        organization_id=document.organization_id,
        document_id=document_id,
        chunk_index=0,
        content="Document content",
    )

    db.add(chunk)

    await db.commit()

    await db.delete(document)

    await db.commit()

    result = await db.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )

    assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_vector_similarity_search(
    db,
    document_data,
):

    document = Document(
        **document_data,
        status="ready",
    )

    db.add(document)
    await db.flush()

    vector_a = [1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 1)

    vector_b = [0.0, 1.0] + [0.0] * (EMBEDDING_DIMENSIONS - 2)

    chunks = [
        DocumentChunk(
            organization_id=document.organization_id,
            document_id=document.id,
            chunk_index=0,
            content="Relevant document chunk",
            embedding=vector_a,
        ),
        DocumentChunk(
            organization_id=document.organization_id,
            document_id=document.id,
            chunk_index=1,
            content="Unrelated document chunk",
            embedding=vector_b,
        ),
    ]

    db.add_all(chunks)

    await db.commit()

    statement = (
        select(DocumentChunk)
        .where(
            DocumentChunk.organization_id == document.organization_id,
            DocumentChunk.embedding.is_not(None),
        )
        .order_by(DocumentChunk.embedding.cosine_distance(vector_a))
        .limit(1)
    )

    result = await db.execute(statement)

    best_chunk = result.scalar_one()

    assert best_chunk.chunk_index == 0
