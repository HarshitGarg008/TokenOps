##What each function does
## Function	                      Responsibility
## base_query()	                  Enforces tenant isolation and document readiness
## semantic_search()	          Retrieves semantically similar chunks
## keyword_search()               Retrieves keyword-matching chunks
## reciprocal_rank_fusion()	      Combines rankings and removes duplicates
## retrieve()	                  Orchestrates the retrieval pipeline

from dataclasses import dataclass, replace
from uuid import UUID

from sqlalchemy import func, literal_column, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.document import Document
from app.models.document_chunk import DocumentChunk


@dataclass
class RetrievedChunk:
    chunk_id: UUID
    document_id: UUID
    filename: str
    content: str
    chunk_index: int
    page_number: int | None
    score: float = 0.0


class HybridRetriever:
    def base_query(self, organization_id: UUID):

        return (
            select(
                DocumentChunk.id.label("chunk_id"),
                DocumentChunk.document_id,
                Document.filename,
                DocumentChunk.content,
                DocumentChunk.chunk_index,
                DocumentChunk.page_number,
            )
            .join(
                Document,
                (Document.id == DocumentChunk.document_id)
                & (Document.organization_id == DocumentChunk.organization_id),
            )
            .where(
                DocumentChunk.organization_id == organization_id,
                Document.organization_id == organization_id,
                Document.status == "ready",
                DocumentChunk.embedding.is_not(None),
            )
        )

    async def semantic_search(
        self,
        db: AsyncSession,
        organization_id: UUID,
        query_embedding: list[float],
        limit: int,
    ) -> list[RetrievedChunk]:

        distance = DocumentChunk.embedding.cosine_distance(query_embedding)

        statement = (
            self.base_query(organization_id)
            .add_columns((1 - distance).label("score"))
            .order_by(
                distance.asc(),
                DocumentChunk.id.asc(),
            )
            .limit(limit)
        )

        result = await db.execute(statement)

        return [RetrievedChunk(**dict(row)) for row in result.mappings().all()]

    async def keyword_search(
        self,
        db: AsyncSession,
        organization_id: UUID,
        question: str,
        limit: int,
    ) -> list[RetrievedChunk]:

        language = literal_column("'english'")

        search_vector = func.to_tsvector(
            language,
            DocumentChunk.content,
        )

        search_query = func.plainto_tsquery(
            language,
            question,
        )

        rank = func.ts_rank_cd(
            search_vector,
            search_query,
        )

        statement = (
            self.base_query(organization_id)
            .add_columns(rank.label("score"))
            .where(search_vector.op("@@")(search_query))
            .order_by(
                rank.desc(),
                DocumentChunk.id.asc(),
            )
            .limit(limit)
        )

        result = await db.execute(statement)

        return [RetrievedChunk(**dict(row)) for row in result.mappings().all()]

    def reciprocal_rank_fusion(
        self,
        semantic_results: list[RetrievedChunk],
        keyword_results: list[RetrievedChunk],
        top_k: int,
    ) -> list[RetrievedChunk]:

        scores: dict[UUID, float] = {}
        chunks: dict[UUID, RetrievedChunk] = {}

        for results in [
            semantic_results,
            keyword_results,
        ]:
            seen: set[UUID] = set()

            for rank, chunk in enumerate(
                results,
                start=1,
            ):
                chunk_id = chunk.chunk_id

                if chunk_id in seen:
                    continue

                seen.add(chunk_id)

                chunks[chunk_id] = chunk

                scores[chunk_id] = scores.get(chunk_id, 0.0) + 1 / (
                    settings.RAG_RRF_K + rank
                )

        ranked_ids = sorted(
            scores,
            key=lambda chunk_id: (
                -scores[chunk_id],
                str(chunk_id),
            ),
        )

        return [
            replace(
                chunks[chunk_id],
                score=scores[chunk_id],
            )
            for chunk_id in ranked_ids[:top_k]
        ]

    async def retrieve(
        self,
        db: AsyncSession,
        organization_id: UUID,
        question: str,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[RetrievedChunk]:

        candidate_limit = max(
            settings.RAG_SEARCH_CANDIDATES,
            top_k,
        )

        semantic_results = await self.semantic_search(
            db=db,
            organization_id=organization_id,
            query_embedding=query_embedding,
            limit=candidate_limit,
        )

        keyword_results = await self.keyword_search(
            db=db,
            organization_id=organization_id,
            question=question,
            limit=candidate_limit,
        )

        return self.reciprocal_rank_fusion(
            semantic_results=semantic_results,
            keyword_results=keyword_results,
            top_k=top_k,
        )


hybrid_retriever = HybridRetriever()
