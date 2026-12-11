import math
from decimal import Decimal

import tiktoken
from langchain_openai import OpenAIEmbeddings

from app.core.config import settings


class EmbeddingEngine:
    def __init__(self):
        self._client: OpenAIEmbeddings | None = None

    def get_client(self) -> OpenAIEmbeddings:

        if self._client is None:
            if not settings.OPENAI_API_KEY:
                raise ValueError("OpenAI API key is not configured.")

            self._client = OpenAIEmbeddings(
                api_key=settings.OPENAI_API_KEY,
                openai_api_base="https://api.openai.com/v1",
                model=settings.RAG_EMBEDDING_MODEL,
                dimensions=settings.RAG_EMBEDDING_DIMENSIONS,
                chunk_size=settings.RAG_EMBEDDING_BATCH_SIZE,
                max_retries=settings.RAG_EMBEDDING_MAX_RETRIES,
                request_timeout=settings.RAG_EMBEDDING_TIMEOUT,
            )

            return self._client

    def count_tokens(self, texts: list[str]) -> int:

        encoding = tiktoken.encoding_for_model(settings.RAG_EMBEDDING_MODEL)

        return sum(
            len(
                encoding.encode(
                    text,
                    disallowed_special=(),
                )
            )
            for text in texts
        )

    def calculate_cost(self, tokens: int) -> Decimal:

        return (
            Decimal(tokens)
            / Decimal(1000000)
            * settings.RAG_EMBEDDING_COST_PER_MILLION_TOKENS
        )

    def validate_vector(
        self,
        vector: list[float],
    ) -> None:

        if len(vector) != settings.RAG_EMBEDDING_DIMENSIONS:
            raise ValueError("Invalid embedding dimensions.")

        if not all(math.isfinite(value) for value in vector):
            raise ValueError("Embedding contains invalid values.")

        if not any(vector):
            raise ValueError("Embedding cannot be a zero vector.")

    async def embed_documents(
        self,
        texts: list[str],
    ) -> list[list[float]]:

        if not texts:
            return []

        if any(not text.strip() for text in texts):
            raise ValueError("Cannot embed empty text.")

        client = self.get_client()

        vectors = await client.aembed_documents(texts)

        if len(vectors) != len(texts):
            raise ValueError("Embedding response count mismatch.")

        for vector in vectors:
            self.validate_vector(vector)

        return vectors

    async def embed_query(
        self,
        query: str,
    ) -> list[float]:

        if not query.strip():
            raise ValueError("Query cannot be empty.")

        client = self.get_client()

        vector = await client.aembed_query(query)

        self.validate_vector(vector)

        return vector


embedding_engine = EmbeddingEngine()
