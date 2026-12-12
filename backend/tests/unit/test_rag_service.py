from uuid import uuid4

import pytest

from app.core.config import settings
from app.rag.retriever import RetrievedChunk
from app.services.rag_service import RAGService


@pytest.fixture
def service():
    return RAGService()


def make_chunk(
    content="Monthly AI budget is $500.",
    page_number=1,
    chunk_index=0,
):
    return RetrievedChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        filename="policy.txt",
        content=content,
        chunk_index=chunk_index,
        page_number=page_number,
        score=0.032,
    )


# ==========================================
# Context building tests
# ==========================================


def test_build_context_empty(service):
    context, sources = service.build_context([])

    assert context == ""
    assert sources == []


def test_build_context_single_chunk(service):
    chunk = make_chunk()

    context, sources = service.build_context([chunk])

    assert "[S1]" in context
    assert "policy.txt" in context
    assert "$500" in context

    assert len(sources) == 1
    assert sources[0].source_id == "S1"
    assert sources[0].chunk_id == chunk.chunk_id
    assert sources[0].document_id == chunk.document_id


def test_build_context_multiple_chunks(service):
    chunks = [
        make_chunk("Budget policy"),
        make_chunk("Caching policy", chunk_index=1),
        make_chunk("Security policy", chunk_index=2),
    ]

    context, sources = service.build_context(chunks)

    assert len(sources) == 3

    assert [s.source_id for s in sources] == ["S1", "S2", "S3"]

    assert "[S1]" in context
    assert "[S2]" in context
    assert "[S3]" in context


def test_build_context_respects_limit(service, monkeypatch):
    monkeypatch.setattr(
        settings,
        "RAG_MAX_CONTEXT_CHARS",
        200,
    )

    chunks = [
        make_chunk("A" * 30),
        make_chunk("B" * 500),
    ]

    context, sources = service.build_context(chunks)

    assert len(context) <= 200
    assert len(sources) == 1
    assert "[S2]" not in context


# ==========================================
# Citation validation tests
# ==========================================


def test_validate_valid_citations(service):
    _, sources = service.build_context([make_chunk()])

    answer, cited_ids = service.validate_citations(
        "The monthly budget is $500. [S1]",
        sources,
    )

    assert "[S1]" in answer
    assert cited_ids == ["S1"]


def test_validate_invalid_citations(service):
    _, sources = service.build_context([make_chunk()])

    answer, cited_ids = service.validate_citations(
        "The monthly budget is $500. [S99]",
        sources,
    )

    assert "[S99]" not in answer
    assert "[unverified citation]" in answer
    assert cited_ids == []


def test_validate_duplicate_citations(service):
    _, sources = service.build_context([make_chunk()])

    answer, cited_ids = service.validate_citations(
        "Budget is $500 [S1]. See policy [S1].",
        sources,
    )

    assert answer.count("[S1]") == 2
    assert cited_ids == ["S1"]


def test_validate_mixed_citations(service):
    _, sources = service.build_context(
        [
            make_chunk(),
            make_chunk("Redis caching policy"),
        ]
    )

    answer, cited_ids = service.validate_citations(
        "Budget [S1], caching [S2], unknown [S9].",
        sources,
    )

    assert cited_ids == ["S1", "S2"]
    assert "[S9]" not in answer
    assert "[unverified citation]" in answer
