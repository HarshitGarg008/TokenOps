import pymupdf
import pytest

from app.core.config import settings
from app.rag.parser import document_parser


def test_parse_txt():

    pages = document_parser.parse(
        filename="policy.txt",
        content=b"TokenOps AI policy.",
    )

    assert len(pages) == 1
    assert pages[0].content == "TokenOps AI policy."
    assert pages[0].page_number is None


def test_parse_markdown():

    pages = document_parser.parse(
        filename="policy.md",
        content=b"# AI Policy\nUse approved models.",
    )

    assert len(pages) == 1
    assert "# AI Policy" in pages[0].content


def test_parse_pdf():

    with pymupdf.open() as document:
        page = document.new_page()

        page.insert_text(
            (72, 72),
            "TokenOps Security Policy",
        )

        content = document.tobytes()

    pages = document_parser.parse(
        filename="policy.pdf",
        content=content,
    )

    assert len(pages) == 1
    assert pages[0].page_number == 1
    assert "TokenOps Security Policy" in pages[0].content


def test_pdf_page_metadata():

    with pymupdf.open() as document:
        for index in range(3):
            page = document.new_page()

            page.insert_text(
                (72, 72),
                f"Page {index + 1}",
            )

        content = document.tobytes()

    pages = document_parser.parse(
        filename="policy.pdf",
        content=content,
    )

    assert [page.page_number for page in pages] == [1, 2, 3]


def test_unsupported_file():

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="image.png",
            content=b"invalid",
        )


def test_empty_document():

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="empty.txt",
            content=b"",
        )


def test_invalid_pdf():

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="invalid.pdf",
            content=b"not a PDF",
        )


def test_invalid_utf8():

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="invalid.txt",
            content=b"\xff\xfe\xfa",
        )


def test_whitespace_document():

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="empty.txt",
            content=b"    \n\n   ",
        )


def test_file_size_limit(monkeypatch):

    monkeypatch.setattr(
        settings,
        "RAG_MAX_FILE_SIZE_MB",
        1,
    )

    content = b"a" * (1024 * 1024 + 1)

    with pytest.raises(ValueError):
        document_parser.parse(
            filename="large.txt",
            content=content,
        )
