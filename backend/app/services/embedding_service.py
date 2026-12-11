import logging
from time import perf_counter
from uuid import UUID, uuid4

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.usage_log import UsageLog
from app.rag.embeddings import embedding_engine
from app.services.budget_service import budget_service

logger = logging.getLogger(__name__)


class DocumentNotFoundError(Exception):
    pass


class DocumentProcessingError(Exception):
    pass


class EmbeddingGenerationError(Exception):
    pass


class EmbeddingService:
    async def process_document(
        self,
        db: AsyncSession,
        organization_id: UUID,
        document_id: UUID,
    ) -> Document:

        # Atomically claim a pending or failed document.
        statement = (
            update(Document)
            .where(
                Document.id == document_id,
                Document.organization_id == organization_id,
                Document.status.in_(["pending", "failed"]),
            )
            .values(
                status="processing",
                error_message=None,
            )
            .returning(Document.id)
        )

        result = await db.execute(statement)

        claimed_id = result.scalar_one_or_none()

        await db.commit()

        if claimed_id is None:
            document = await self.get_document(
                db,
                organization_id,
                document_id,
            )

            if document.status == "ready":
                return document

            raise DocumentProcessingError("Document is already being processed.")

        try:
            while True:
                # Fetch only chunks that still need embeddings.
                statement = (
                    select(DocumentChunk)
                    .where(
                        DocumentChunk.organization_id == organization_id,
                        DocumentChunk.document_id == document_id,
                        DocumentChunk.embedding.is_(None),
                    )
                    .order_by(DocumentChunk.chunk_index.asc())
                    .limit(settings.RAG_EMBEDDING_BATCH_SIZE)
                )

                result = await db.execute(statement)

                chunks = list(result.scalars().all())

                if not chunks:
                    break

                chunk_ids = [chunk.id for chunk in chunks]

                texts = [chunk.content for chunk in chunks]

                # Reuse existing organization budget enforcement.
                await budget_service.enforce_budget(
                    db=db,
                    organization_id=organization_id,
                )

                # Release the database transaction before
                # making the external network request.
                await db.commit()

                input_tokens = embedding_engine.count_tokens(texts)

                cost = embedding_engine.calculate_cost(input_tokens)

                start = perf_counter()

                vectors = await embedding_engine.embed_documents(texts)

                latency_ms = int((perf_counter() - start) * 1000)

                # Record successful provider usage.
                usage_log = UsageLog(
                    request_id=uuid4(),
                    organization_id=organization_id,
                    requested_model=settings.RAG_EMBEDDING_MODEL,
                    selected_model=settings.RAG_EMBEDDING_MODEL,
                    actual_model=(f"openai/{settings.RAG_EMBEDDING_MODEL}"),
                    routing_reason="document_embedding",
                    provider="openai",
                    prompt_tokens=input_tokens,
                    completion_tokens=0,
                    total_tokens=input_tokens,
                    cost_usd=cost,
                    latency_ms=latency_ms,
                    status="success",
                    cache_hit=False,
                )

                db.add(usage_log)

                await db.commit()

                # Store generated vectors.
                for chunk_id, vector in zip(
                    chunk_ids,
                    vectors,
                    strict=True,
                ):
                    await db.execute(
                        update(DocumentChunk)
                        .where(
                            DocumentChunk.id == chunk_id,
                            DocumentChunk.organization_id == organization_id,
                            DocumentChunk.document_id == document_id,
                        )
                        .values(
                            embedding=vector,
                        )
                    )

                # Persist each successful batch.
                await db.commit()

            document = await self.get_document(
                db,
                organization_id,
                document_id,
            )

            if document.chunk_count == 0:
                raise ValueError("Document contains no chunks.")

            document.status = "ready"
            document.error_message = None

            await db.commit()
            await db.refresh(document)

            return document

        except Exception as exc:
            await db.rollback()

            logger.exception(
                "Embedding generation failed for document %s",
                document_id,
            )

            await db.execute(
                update(Document)
                .where(
                    Document.id == document_id,
                    Document.organization_id == organization_id,
                    Document.status == "processing",
                )
                .values(
                    status="failed",
                    error_message=(
                        "Document embedding failed. "
                        "Check configuration, budget or provider availability."
                    ),
                )
            )

            await db.commit()

            from app.services.budget_service import (
                BudgetExceededError,
                BudgetPricingUnavailableError,
            )

            if isinstance(
                exc,
                (
                    BudgetExceededError,
                    BudgetPricingUnavailableError,
                    DocumentNotFoundError,
                ),
            ):
                raise

            raise EmbeddingGenerationError(
                "Unable to generate document embeddings."
            ) from exc

    async def get_document(
        self,
        db: AsyncSession,
        organization_id: UUID,
        document_id: UUID,
    ) -> Document:

        statement = select(Document).where(
            Document.id == document_id,
            Document.organization_id == organization_id,
        )

        result = await db.execute(statement)

        document = result.scalar_one_or_none()

        if document is None:
            raise DocumentNotFoundError("Document not found.")

        return document


embedding_service = EmbeddingService()
