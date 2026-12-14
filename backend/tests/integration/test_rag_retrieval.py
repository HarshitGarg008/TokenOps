from uuid import uuid4

import pytest

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.organization import Organization
from app.rag.retriever import hybrid_retriever

# ==========================================
# Test Helpers
# ==========================================


def make_embedding(index: int = 0) -> list[float]:
    vector = [0.0] * 1536
    vector[index] = 1.0
    return vector


async def create_document(
    db,
    organization_id,
    content,
    embedding=None,
    status="ready",
    filename="policy.txt",
):
    document = Document(
        id=uuid4(),
        organization_id=organization_id,
        filename=filename,
        content_type="text/plain",
        file_size_bytes=len(content.encode("utf-8")),
        status=status,
        chunk_count=1,
    )

    db.add(document)
    await db.flush()

    chunk = DocumentChunk(
        id=uuid4(),
        organization_id=organization_id,
        document_id=document.id,
        chunk_index=0,
        content=content,
        embedding=embedding,
        page_number=1,
    )

    db.add(chunk)
    await db.flush()

    return chunk


async def create_other_organization(db):
    organization = Organization(
        name="Other Organization",
        slug=f"other-org-{uuid4().hex[:8]}",
        is_active=True,
    )

    db.add(organization)
    await db.flush()

    return organization


# ==========================================
# Test 1: Semantic Search
# ==========================================


@pytest.mark.asyncio
async def test_semantic_search(db, organization):
    relevant = await create_document(
        db,
        organization.id,
        content="Monthly AI budget is $500.",
        embedding=make_embedding(0),
    )

    irrelevant = await create_document(
        db,
        organization.id,
        content="Redis cache expires after 3600 seconds.",
        embedding=make_embedding(1),
    )

    results = await hybrid_retriever.semantic_search(
        db=db,
        organization_id=organization.id,
        query_embedding=make_embedding(0),
        limit=5,
    )

    assert len(results) == 2
    assert results[0].chunk_id == relevant.id
    assert results[1].chunk_id == irrelevant.id
    assert results[0].score == pytest.approx(1.0)
    assert results[0].score > results[1].score


# ==========================================
# Test 2: Keyword Search
# ==========================================


@pytest.mark.asyncio
async def test_keyword_search(db, organization):
    relevant = await create_document(
        db,
        organization.id,
        content="Monthly engineering budget is $500.",
        embedding=make_embedding(0),
    )

    await create_document(
        db,
        organization.id,
        content="Redis cache expiration is 3600 seconds.",
        embedding=make_embedding(1),
    )

    results = await hybrid_retriever.keyword_search(
        db=db,
        organization_id=organization.id,
        question="engineering budget",
        limit=5,
    )

    assert len(results) == 1
    assert results[0].chunk_id == relevant.id
    assert results[0].score > 0


# ==========================================
# Test 3: Hybrid Retrieval
# ==========================================


@pytest.mark.asyncio
async def test_hybrid_retrieval(db, organization):
    relevant = await create_document(
        db,
        organization.id,
        content="Monthly engineering budget is $500.",
        embedding=make_embedding(0),
    )

    await create_document(
        db,
        organization.id,
        content="Redis cache configuration.",
        embedding=make_embedding(1),
    )

    results = await hybrid_retriever.retrieve(
        db=db,
        organization_id=organization.id,
        question="engineering budget",
        query_embedding=make_embedding(0),
        top_k=2,
    )

    assert len(results) == 2
    assert results[0].chunk_id == relevant.id
    assert results[0].score > results[1].score

    chunk_ids = [result.chunk_id for result in results]

    assert len(chunk_ids) == len(set(chunk_ids))


# ==========================================
# Test 4: Semantic Tenant Isolation
# ==========================================


@pytest.mark.asyncio
async def test_semantic_tenant_isolation(db, organization):
    other_org = await create_other_organization(db)

    own_chunk = await create_document(
        db,
        organization.id,
        content="Our organization's AI policy.",
        embedding=make_embedding(1),
    )

    foreign_chunk = await create_document(
        db,
        other_org.id,
        content="Confidential AI budget policy.",
        embedding=make_embedding(0),
    )

    results = await hybrid_retriever.semantic_search(
        db=db,
        organization_id=organization.id,
        query_embedding=make_embedding(0),
        limit=10,
    )

    result_ids = {result.chunk_id for result in results}

    assert result_ids == {own_chunk.id}
    assert foreign_chunk.id not in result_ids


# ==========================================
# Test 5: Keyword Tenant Isolation
# ==========================================


@pytest.mark.asyncio
async def test_keyword_tenant_isolation(db, organization):
    other_org = await create_other_organization(db)

    own_chunk = await create_document(
        db,
        organization.id,
        content="Engineering budget is $500.",
        embedding=make_embedding(0),
    )

    foreign_chunk = await create_document(
        db,
        other_org.id,
        content="Confidential engineering budget is $10000.",
        embedding=make_embedding(0),
    )

    results = await hybrid_retriever.keyword_search(
        db=db,
        organization_id=organization.id,
        question="engineering budget",
        limit=10,
    )

    result_ids = {result.chunk_id for result in results}

    assert result_ids == {own_chunk.id}
    assert foreign_chunk.id not in result_ids


# ==========================================
# Test 6: Pending Documents Excluded
# ==========================================


@pytest.mark.asyncio
async def test_pending_documents_excluded(db, organization):
    ready_chunk = await create_document(
        db,
        organization.id,
        content="Engineering budget is $500.",
        embedding=make_embedding(0),
        status="ready",
    )

    pending_chunk = await create_document(
        db,
        organization.id,
        content="Engineering budget is $900.",
        embedding=make_embedding(0),
        status="pending",
    )

    semantic_results = await hybrid_retriever.semantic_search(
        db=db,
        organization_id=organization.id,
        query_embedding=make_embedding(0),
        limit=10,
    )

    keyword_results = await hybrid_retriever.keyword_search(
        db=db,
        organization_id=organization.id,
        question="engineering budget",
        limit=10,
    )

    for results in (semantic_results, keyword_results):
        result_ids = {result.chunk_id for result in results}

        assert result_ids == {ready_chunk.id}
        assert pending_chunk.id not in result_ids


# ==========================================
# Test 7: Unembedded Chunks Excluded
# ==========================================


@pytest.mark.asyncio
async def test_unembedded_chunks_excluded(db, organization):
    embedded_chunk = await create_document(
        db,
        organization.id,
        content="Engineering budget is $500.",
        embedding=make_embedding(0),
    )

    unembedded_chunk = await create_document(
        db,
        organization.id,
        content="Engineering budget is $900.",
        embedding=None,
    )

    semantic_results = await hybrid_retriever.semantic_search(
        db=db,
        organization_id=organization.id,
        query_embedding=make_embedding(0),
        limit=10,
    )

    keyword_results = await hybrid_retriever.keyword_search(
        db=db,
        organization_id=organization.id,
        question="engineering budget",
        limit=10,
    )

    for results in (semantic_results, keyword_results):
        result_ids = {result.chunk_id for result in results}

        assert result_ids == {embedded_chunk.id}
        assert unembedded_chunk.id not in result_ids
