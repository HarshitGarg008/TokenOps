from uuid import uuid4

import pytest

from app.core.config import settings
from app.rag.retriever import HybridRetriever, RetrievedChunk


@pytest.fixture
def retriever():
    return HybridRetriever()


def make_chunk(content="Test document", score=0.0):
    return RetrievedChunk(
        chunk_id=uuid4(),
        document_id=uuid4(),
        filename="policy.txt",
        content=content,
        chunk_index=0,
        page_number=1,
        score=score,
    )


def test_rrf_empty_results(retriever):
    results = retriever.reciprocal_rank_fusion([], [], top_k=5)

    assert results == []


def test_rrf_semantic_only(retriever):
    a = make_chunk("A")
    b = make_chunk("B")

    results = retriever.reciprocal_rank_fusion([a, b], [], top_k=5)

    assert len(results) == 2
    assert results[0].chunk_id == a.chunk_id
    assert results[0].score > results[1].score


def test_rrf_keyword_only(retriever):
    a = make_chunk("A")
    b = make_chunk("B")

    results = retriever.reciprocal_rank_fusion([], [a, b], top_k=5)

    assert len(results) == 2
    assert results[0].chunk_id == a.chunk_id


def test_rrf_combines_rankings(retriever):
    a = make_chunk("A")
    b = make_chunk("B")
    c = make_chunk("C")

    results = retriever.reciprocal_rank_fusion([a, b], [c, b], top_k=5)

    assert len(results) == 3
    assert results[0].chunk_id == b.chunk_id

    expected = 2 / (settings.RAG_RRF_K + 2)

    assert results[0].score == pytest.approx(expected)


def test_rrf_removes_duplicate_chunks(retriever):
    a = make_chunk("A")

    results = retriever.reciprocal_rank_fusion([a, a], [a], top_k=5)

    assert len(results) == 1

    expected = 2 / (settings.RAG_RRF_K + 1)

    assert results[0].score == pytest.approx(expected)


def test_rrf_respects_top_k(retriever):
    chunks = [make_chunk(str(i)) for i in range(10)]

    results = retriever.reciprocal_rank_fusion(chunks, chunks, top_k=3)

    assert len(results) == 3
