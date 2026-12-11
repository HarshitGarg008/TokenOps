from dataclasses import dataclass

from langchain_text_splitters import (
    RecursiveCharacterTextSplitter,
)

from app.core.config import settings
from app.rag.parser import ParsedPage


@dataclass
class TextChunk:
    content: str
    chunk_index: int
    page_number: int | None = None


class DocumentChunker:
    def split(
        self,
        pages: list[ParsedPage],
    ) -> list[TextChunk]:

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.RAG_CHUNK_SIZE,
            chunk_overlap=settings.RAG_CHUNK_OVERLAP,
            length_function=len,
            separators=[
                "\n\n",
                "\n",
                ". ",
                " ",
                "",
            ],
        )

        chunks = []

        for page in pages:
            texts = splitter.split_text(page.content)

            for text in texts:
                text = text.strip()

                if not text:
                    continue

                if len(chunks) >= settings.RAG_MAX_CHUNKS:
                    raise ValueError("Document exceeds maximum chunk limit.")

                chunks.append(
                    TextChunk(
                        content=text,
                        chunk_index=len(chunks),
                        page_number=page.page_number,
                    )
                )

        if not chunks:
            raise ValueError("No valid document chunks generated.")

        return chunks


document_chunker = DocumentChunker()
