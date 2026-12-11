from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models.document_chunk import DocumentChunk
from app.models.organization import Organization
from app.services.knowledge_service import (
    knowledge_service,
)


@pytest.mark.asyncio
async def test_upload_document(db, organization):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"TokenOps AI policy. " * 100,
    )

    assert document.id is not None
    assert document.status == "pending"
    assert document.chunk_count > 1

    chunks = await knowledge_service.get_document_chunks(
        db=db,
        organization_id=organization.id,
        document_id=document.id,
    )

    assert len(chunks) == document.chunk_count

    assert all(chunk.embedding is None for chunk in chunks)


@pytest.mark.asyncio
async def test_list_documents(db, organization):

    await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"AI policy.",
    )

    documents = await knowledge_service.list_documents(
        db=db,
        organization_id=organization.id,
    )

    assert len(documents) == 1
    assert documents[0].filename == "policy.txt"


@pytest.mark.asyncio
async def test_delete_document(db, organization):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="policy.txt",
        content=b"AI policy.",
    )

    document_id = document.id

    deleted = await knowledge_service.delete_document(
        db=db,
        organization_id=organization.id,
        document_id=document_id,
    )

    assert deleted is True

    result = await db.execute(
        select(DocumentChunk).where(DocumentChunk.document_id == document_id)
    )

    assert result.scalars().all() == []


@pytest.mark.asyncio
async def test_tenant_isolation(db, organization):

    document = await knowledge_service.upload_document(
        db=db,
        organization_id=organization.id,
        uploaded_by=None,
        filename="private_policy.txt",
        content=b"Confidential organization policy.",
    )

    another_org = Organization(
        name="Another Organization",
        slug=f"another-{uuid4().hex[:8]}",
        is_active=True,
    )

    db.add(another_org)

    await db.commit()

    documents = await knowledge_service.list_documents(
        db=db,
        organization_id=another_org.id,
    )

    assert documents == []

    result = await knowledge_service.get_document(
        db=db,
        organization_id=another_org.id,
        document_id=document.id,
    )

    assert result is None

    chunks = await knowledge_service.get_document_chunks(
        db=db,
        organization_id=another_org.id,
        document_id=document.id,
    )

    assert chunks == []

    deleted = await knowledge_service.delete_document(
        db=db,
        organization_id=another_org.id,
        document_id=document.id,
    )

    assert deleted is False


@pytest.mark.asyncio
async def test_invalid_upload_not_persisted(
    db,
    organization,
):

    with pytest.raises(ValueError):
        await knowledge_service.upload_document(
            db=db,
            organization_id=organization.id,
            uploaded_by=None,
            filename="invalid.pdf",
            content=b"not a PDF",
        )

    documents = await knowledge_service.list_documents(
        db=db,
        organization_id=organization.id,
    )

    assert documents == []
