from pathlib import Path
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.rag.chunker import document_chunker
from app.rag.parser import document_parser


class KnowledgeService:
    async def upload_document(
        self,
        db: AsyncSession,
        organization_id: UUID,
        uploaded_by: UUID | None,
        filename: str,
        content: bytes,
    ) -> Document:

        filename = Path(filename.replace("\\", "/")).name

        if not filename or len(filename) > 255:
            raise ValueError("Invalid filename.")

        content_type = document_parser.validate(
            filename=filename,
            content=content,
        )

        pages = await run_in_threadpool(
            document_parser.parse,
            filename,
            content,
        )

        chunks = await run_in_threadpool(
            document_chunker.split,
            pages,
        )

        document = Document(
            organization_id=organization_id,
            uploaded_by=uploaded_by,
            filename=filename,
            content_type=content_type,
            file_size_bytes=len(content),
            status="pending",
            chunk_count=len(chunks),
        )

        try:
            db.add(document)

            await db.flush()

            chunk_records = [
                DocumentChunk(
                    organization_id=organization_id,
                    document_id=document.id,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    page_number=chunk.page_number,
                    embedding=None,
                )
                for chunk in chunks
            ]

            db.add_all(chunk_records)

            await db.commit()

        except Exception:
            await db.rollback()
            raise

        await db.refresh(document)

        return document

    async def list_documents(
        self,
        db: AsyncSession,
        organization_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Document]:

        statement = (
            select(Document)
            .where(Document.organization_id == organization_id)
            .order_by(
                Document.created_at.desc(),
                Document.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def get_document(
        self,
        db: AsyncSession,
        organization_id: UUID,
        document_id: UUID,
    ) -> Document | None:

        statement = select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none()

    async def get_document_chunks(
        self,
        db: AsyncSession,
        organization_id: UUID,
        document_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[DocumentChunk]:

        statement = (
            select(DocumentChunk)
            .where(
                DocumentChunk.organization_id == organization_id,
                DocumentChunk.document_id == document_id,
            )
            .order_by(DocumentChunk.chunk_index.asc())
            .limit(limit)
            .offset(offset)
        )

        result = await db.execute(statement)

        return list(result.scalars().all())

    async def delete_document(
        self,
        db: AsyncSession,
        organization_id: UUID,
        document_id: UUID,
    ) -> bool:

        statement = (
            delete(Document)
            .where(
                Document.id == document_id,
                Document.organization_id == organization_id,
                Document.status != "processing",
            )
            .returning(Document.id)
        )

        result = await db.execute(statement)

        deleted_id = result.scalar_one_or_none()

        if deleted_id is not None:
            await db.commit()
            return True

        document = await self.get_document(
            db=db,
            organization_id=organization_id,
            document_id=document_id,
        )

        if document is not None:
            await db.rollback()

            raise ValueError("Cannot delete a document while processing.")

        await db.rollback()

        return False


knowledge_service = KnowledgeService()
