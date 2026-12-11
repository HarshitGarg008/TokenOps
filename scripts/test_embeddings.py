import asyncio

from app.rag.embeddings import embedding_engine


async def main():

    texts = [
        "TokenOps monitors AI spending.",
        "Redis caches deterministic LLM responses.",
        "PostgreSQL stores document embeddings.",
    ]

    vectors = await embedding_engine.embed_documents(
        texts
    )

    tokens = embedding_engine.count_tokens(texts)

    cost = embedding_engine.calculate_cost(tokens)

    print("Generated embeddings:", len(vectors))

    print("Embedding dimensions:", len(vectors[0]))

    print("First 5 values:", vectors[0][:5])

    print("Estimated input tokens:", tokens)

    print("Estimated cost:", cost)

    assert len(vectors) == 3

    assert all(
        len(vector) == 1536
        for vector in vectors
    )

    print("Embedding test successful!")


if __name__ == "__main__":
    asyncio.run(main())