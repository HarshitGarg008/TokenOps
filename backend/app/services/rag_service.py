import re
from decimal import Decimal
from time import perf_counter
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.guardrails.engine import guardrail_engine
from app.models.document import Document
from app.models.usage_log import UsageLog
from app.observability.instrumentation import observe
from app.rag.embeddings import embedding_engine
from app.rag.prompts import rag_prompt
from app.rag.retriever import RetrievedChunk, hybrid_retriever
from app.schemas.gateway import ChatRequest
from app.schemas.knowledge import (
    RAGQueryRequest,
    RAGQueryResponse,
    SourceCitation,
)
from app.services.budget_service import budget_service
from app.services.gateway_service import gateway_service


class RAGService:
    def build_context(
        self,
        chunks: list[RetrievedChunk],
    ) -> tuple[str, list[SourceCitation]]:

        context_parts: list[str] = []
        sources: list[SourceCitation] = []

        current_length = 0

        for chunk in chunks:
            source_id = f"S{len(sources) + 1}"

            page = chunk.page_number if chunk.page_number is not None else "N/A"

            section = (
                f"[{source_id}]\n"
                f"Document: {chunk.filename}\n"
                f"Page: {page}\n"
                f"Chunk: {chunk.chunk_index}\n\n"
                f"{chunk.content}"
            )

            section_length = len(section) + 2

            if current_length + section_length > settings.RAG_MAX_CONTEXT_CHARS:
                break

            context_parts.append(section)

            sources.append(
                SourceCitation(
                    source_id=source_id,
                    document_id=chunk.document_id,
                    chunk_id=chunk.chunk_id,
                    filename=chunk.filename,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    relevance_score=chunk.score,
                )
            )

            current_length += section_length

        return "\n\n".join(context_parts), sources

    def validate_citations(
        self,
        answer: str,
        sources: list[SourceCitation],
    ) -> tuple[str, list[str]]:

        valid_ids = {source.source_id for source in sources}

        cited_ids: list[str] = []

        def replace_citation(match):

            source_id = match.group(1)

            if source_id not in valid_ids:
                return "[unverified citation]"

            if source_id not in cited_ids:
                cited_ids.append(source_id)

            return match.group(0)

        answer = re.sub(
            r"\[(S\d+)\]",
            replace_citation,
            answer,
        )

        return answer, cited_ids

    async def has_ready_documents(
        self,
        db: AsyncSession,
        organization_id: UUID,
    ) -> bool:

        statement = (
            select(Document.id)
            .where(
                Document.organization_id == organization_id,
                Document.status == "ready",
            )
            .limit(1)
        )

        result = await db.execute(statement)

        return result.scalar_one_or_none() is not None

    async def generate_query_embedding(
        self,
        db: AsyncSession,
        organization_id: UUID,
        question: str,
    ) -> tuple[list[float], int, Decimal]:

        await budget_service.enforce_budget(
            db=db,
            organization_id=organization_id,
        )

        await db.commit()

        tokens = embedding_engine.count_tokens([question])

        cost = embedding_engine.calculate_cost(tokens)

        start = perf_counter()

        vector = await embedding_engine.embed_query(question)

        latency_ms = int((perf_counter() - start) * 1000)

        db.add(
            UsageLog(
                request_id=uuid4(),
                organization_id=organization_id,
                requested_model=settings.RAG_EMBEDDING_MODEL,
                selected_model=settings.RAG_EMBEDDING_MODEL,
                actual_model=f"openai/{settings.RAG_EMBEDDING_MODEL}",
                routing_reason="query_embedding",
                provider="openai",
                prompt_tokens=tokens,
                completion_tokens=0,
                total_tokens=tokens,
                cost_usd=cost,
                latency_ms=latency_ms,
                status="success",
                cache_hit=False,
            )
        )

        try:
            await db.commit()

        except Exception:
            await db.rollback()
            raise

        return vector, tokens, cost

    @observe("rag.query")
    async def query(
        self,
        db: AsyncSession,
        organization_id: UUID,
        request: RAGQueryRequest,
    ) -> RAGQueryResponse:

        start = perf_counter()

        request_id = uuid4()

        question = guardrail_engine.validate_input(request.question.strip())

        if not question:
            raise ValueError("Question cannot be empty.")

        if len(question) > settings.RAG_MAX_QUESTION_LENGTH:
            raise ValueError("Question is too long.")

        # Step 1: Check document availability

        if not await self.has_ready_documents(
            db,
            organization_id,
        ):
            return RAGQueryResponse(
                request_id=request_id,
                question=question,
                answer=(
                    "No processed documents are available "
                    "in your organization's knowledge base."
                ),
                sources=[],
                cited_source_ids=[],
                retrieved_chunks=0,
                total_cost_usd=Decimal(0),
                latency_ms=int((perf_counter() - start) * 1000),
            )

        # Step 2: Generate query embedding
        
        (
            query_embedding,
            embedding_tokens,
            embedding_cost,
        ) = await self.generate_query_embedding(
            db=db,
            organization_id=organization_id,
            question=question,
        )

        # Step 3: Hybrid retrieval

        chunks = await hybrid_retriever.retrieve(
            db=db,
            organization_id=organization_id,
            question=question,
            query_embedding=query_embedding,
            top_k=request.top_k,
        )

        # Step 4: Build context and citations

        context, sources = self.build_context(chunks)
        if context:
            context = guardrail_engine.validate_input(context)

        await db.commit()

        if not context:
            return RAGQueryResponse(
                request_id=request_id,
                question=question,
                answer=(
                    "The knowledge base does not contain "
                    "enough information to answer "
                    "your question."
                ),
                sources=[],
                cited_source_ids=[],
                retrieved_chunks=0,
                embedding_tokens=embedding_tokens,
                embedding_cost_usd=embedding_cost,
                total_cost_usd=embedding_cost,
                latency_ms=int((perf_counter() - start) * 1000),
            )

        # Step 5: Format LangChain prompt

        messages = rag_prompt.format_messages(
            context=context,
            question=question,
        )

        gateway_messages = [
            {
                "role": ("system" if message.type == "system" else "user"),
                "content": message.content,
            }
            for message in messages
        ]

        # Step 6: Generate answer through GatewayService

        gateway_request = ChatRequest.model_validate(
            {
                "model": request.model or settings.RAG_GENERATION_MODEL,
                "messages": gateway_messages,
                "temperature": 0.0,
                "max_tokens": settings.RAG_GENERATION_MAX_TOKENS,
            }
        )

        response = await gateway_service.chat(
            request=gateway_request,
            db=db,
            organization_id=organization_id,
            team_id=None,
        )

        # Step 7: Validate citations

        answer, cited_ids = self.validate_citations(
            response.content,
            sources,
        )

        # Step 8: Calculate total RAG cost

        generation_cost = (
            Decimal(str(response.estimated_cost_usd))
            if response.estimated_cost_usd is not None
            else None
        )

        total_cost = (
            embedding_cost + generation_cost if generation_cost is not None else None
        )

        # Step 9: Return complete response

        return RAGQueryResponse(
            request_id=response.request_id,
            question=question,
            answer=answer,
            sources=sources,
            cited_source_ids=cited_ids,
            retrieved_chunks=len(sources),
            requested_model=response.requested_model,
            actual_model=response.actual_model,
            embedding_tokens=embedding_tokens,
            generation_tokens=(
                0 if response.cache_hit else response.usage.total_tokens
            ),
            embedding_cost_usd=embedding_cost,
            generation_cost_usd=generation_cost,
            total_cost_usd=total_cost,
            latency_ms=int((perf_counter() - start) * 1000),
            cache_hit=response.cache_hit,
            generation_prompt_tokens=(
                0 if response.cache_hit else response.usage.prompt_tokens
            ),
            generation_completion_tokens=(
                0 if response.cache_hit else response.usage.completion_tokens
            ),
        )


rag_service = RAGService()
