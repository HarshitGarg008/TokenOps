from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

import pymupdf

from app.core.config import settings


@dataclass
class ParsedPage:
    content: str
    page_number: int | None = None


class DocumentParser:
    SUPPORTED_EXTENSIONS: ClassVar[dict[str, str]] = {
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".md": "text/markdown",
    }

    def validate(
        self,
        filename: str,
        content: bytes,
    ) -> str:

        extension = Path(filename).suffix.lower()

        if extension not in self.SUPPORTED_EXTENSIONS:
            raise ValueError(
                "Unsupported file type. Only PDF, TXT and Markdown are supported."
            )

        if not content:
            raise ValueError("Document is empty.")

        max_size = settings.RAG_MAX_FILE_SIZE_MB * 1024 * 1024

        if len(content) > max_size:
            raise ValueError(f"File exceeds {settings.RAG_MAX_FILE_SIZE_MB} MB limit.")

        return self.SUPPORTED_EXTENSIONS[extension]

    def parse(
        self,
        filename: str,
        content: bytes,
    ) -> list[ParsedPage]:

        content_type = self.validate(
            filename,
            content,
        )

        if content_type == "application/pdf":
            pages = self._parse_pdf(content)
        else:
            pages = self._parse_text(content)

        if not pages:
            raise ValueError("No extractable text found in document.")

        return pages

    def _parse_pdf(
        self,
        content: bytes,
    ) -> list[ParsedPage]:

        pages = []

        if not content.startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file.")

        try:
            with pymupdf.open(
                stream=content,
                filetype="pdf",
            ) as document:
                if document.needs_pass:
                    raise ValueError("Password-protected PDFs are unsupported.")

                if len(document) > settings.RAG_MAX_PAGES:
                    raise ValueError("PDF exceeds maximum page limit.")

                for index, page in enumerate(document):
                    text = page.get_text(sort=True).strip()

                    if text:
                        pages.append(
                            ParsedPage(
                                content=text,
                                page_number=index + 1,
                            )
                        )

        except (pymupdf.FileDataError, RuntimeError) as exc:
            raise ValueError("Unable to parse PDF document.") from exc

        return pages

    def _parse_text(
        self,
        content: bytes,
    ) -> list[ParsedPage]:

        try:
            text = content.decode("utf-8-sig").strip()

        except UnicodeDecodeError as exc:
            raise ValueError("Text documents must use UTF-8 encoding.") from exc

        if "\x00" in text:
            raise ValueError("Invalid text document.")

        if not text:
            return []

        return [
            ParsedPage(
                content=text,
                page_number=None,
            )
        ]


document_parser = DocumentParser()
