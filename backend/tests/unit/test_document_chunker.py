import pytest

from app.core.config import settings
from app.rag.chunker import document_chunker
from app.rag.parser import ParsedPage


def test_generate_chunks():

    pages = [
        ParsedPage(
            content="TokenOps AI policy. " * 200,
            page_number=1,
        )
    ]

    chunks = document_chunker.split(pages)

    assert len(chunks) > 1


def test_chunk_size():

    pages = [
        ParsedPage(
            content="TokenOps security policy. " * 200,
        )
    ]

    chunks = document_chunker.split(pages)

    assert all(len(chunk.content) <= settings.RAG_CHUNK_SIZE for chunk in chunks)


def test_sequential_chunk_indexes():

    pages = [
        ParsedPage(
            content="AI policy. " * 200,
        )
    ]

    chunks = document_chunker.split(pages)

    assert [chunk.chunk_index for chunk in chunks] == list(range(len(chunks)))


def test_page_metadata():

    pages = [
        ParsedPage(
            content="First page. " * 100,
            page_number=1,
        ),
        ParsedPage(
            content="Second page. " * 100,
            page_number=2,
        ),
    ]

    chunks = document_chunker.split(pages)

    assert {chunk.page_number for chunk in chunks} == {1, 2}


def test_empty_pages():

    with pytest.raises(ValueError):
        document_chunker.split([])


def test_chunk_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RAG_MAX_CHUNKS",
        1,
    )

    pages = [
        ParsedPage(
            content="TokenOps policy. " * 200,
        )
    ]

    with pytest.raises(ValueError):
        document_chunker.split(pages)


def test_chunk_overlap(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RAG_CHUNK_SIZE",
        10,
    )

    monkeypatch.setattr(
        settings,
        "RAG_CHUNK_OVERLAP",
        3,
    )

    pages = [
        ParsedPage(
            content="abcdefghijklmnopqrstuvwxyz",
        )
    ]

    chunks = document_chunker.split(pages)

    assert len(chunks) > 1

    assert chunks[0].content[-3:] == chunks[1].content[:3]
