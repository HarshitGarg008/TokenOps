from decimal import Decimal
from unittest.mock import AsyncMock, Mock

import pytest

from app.core.config import settings
from app.rag.embeddings import EmbeddingEngine


@pytest.fixture
def engine():
    return EmbeddingEngine()


@pytest.fixture
def vector():
    return [0.1] * 1536


def test_count_tokens(engine):

    tokens = engine.count_tokens(["TokenOps monitors AI spending."])

    assert tokens > 0


def test_empty_token_count(engine):

    assert engine.count_tokens([]) == 0


def test_calculate_cost(engine, monkeypatch):

    monkeypatch.setattr(
        settings,
        "RAG_EMBEDDING_COST_PER_MILLION_TOKENS",
        Decimal("0.02"),
    )

    cost = engine.calculate_cost(1_000_000)

    assert cost == Decimal("0.02")


def test_zero_token_cost(engine):

    assert engine.calculate_cost(0) == Decimal(0)


def test_valid_vector(engine, vector):

    engine.validate_vector(vector)


def test_invalid_dimensions(engine):

    with pytest.raises(ValueError):
        engine.validate_vector([0.1] * 384)


def test_invalid_vector_values(engine):

    vector = [0.1] * 1536

    vector[0] = float("nan")

    with pytest.raises(ValueError):
        engine.validate_vector(vector)


def test_zero_vector(engine):

    with pytest.raises(ValueError):
        engine.validate_vector([0.0] * 1536)


@pytest.mark.asyncio
async def test_embed_documents(
    engine,
    vector,
    monkeypatch,
):

    client = Mock()

    client.aembed_documents = AsyncMock(return_value=[vector, vector])

    monkeypatch.setattr(
        engine,
        "get_client",
        lambda: client,
    )

    result = await engine.embed_documents(["First document", "Second document"])

    assert len(result) == 2

    assert len(result[0]) == 1536

    client.aembed_documents.assert_awaited_once()


@pytest.mark.asyncio
async def test_embed_query(
    engine,
    vector,
    monkeypatch,
):

    client = Mock()

    client.aembed_query = AsyncMock(return_value=vector)

    monkeypatch.setattr(
        engine,
        "get_client",
        lambda: client,
    )

    result = await engine.embed_query("What is TokenOps?")

    assert len(result) == 1536

    client.aembed_query.assert_awaited_once()


@pytest.mark.asyncio
async def test_empty_documents(engine):

    assert await engine.embed_documents([]) == []


@pytest.mark.asyncio
async def test_empty_query(engine):

    with pytest.raises(ValueError):
        await engine.embed_query("   ")


@pytest.mark.asyncio
async def test_embedding_count_mismatch(
    engine,
    vector,
    monkeypatch,
):

    client = Mock()

    client.aembed_documents = AsyncMock(return_value=[vector])

    monkeypatch.setattr(
        engine,
        "get_client",
        lambda: client,
    )

    with pytest.raises(ValueError):
        await engine.embed_documents(["First", "Second"])


def test_missing_api_key(engine, monkeypatch):

    monkeypatch.setattr(
        settings,
        "OPENAI_API_KEY",
        "",
    )

    with pytest.raises(ValueError):
        engine.get_client()
