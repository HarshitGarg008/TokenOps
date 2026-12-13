import type { RAGQueryResponse } from "@/types/knowledge";

export function createRAGResponse(
  overrides: Partial<RAGQueryResponse> = {}
): RAGQueryResponse {
  return {
    request_id: "test-request-001",
    question: "What is our monthly AI budget?",
    answer: "The monthly AI budget is $500. [S1]",

    sources: [
      {
        source_id: "S1",
        document_id: "document-001",
        chunk_id: "chunk-001",
        filename: "engineering-policy.txt",
        page_number: null,
        chunk_index: 0,
        content: "The monthly engineering AI budget is $500.",
        relevance_score: 0.032,
      },
    ],

    cited_source_ids: ["S1"],
    retrieved_chunks: 1,

    requested_model: "smart-model",
    actual_model: "test-model",

    embedding_tokens: 20,
    generation_tokens: 100,

    embedding_cost_usd: "0.000002",
    generation_cost_usd: "0.000100",
    total_cost_usd: "0.000102",

    latency_ms: 1200,
    cache_hit: false,

    ...overrides,
  };
}