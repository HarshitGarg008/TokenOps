// ==========================================
// Document Status
// ==========================================

export type DocumentStatus =
  | "pending"
  | "processing"
  | "ready"
  | "failed";

// ==========================================
// Document Response
// ==========================================

export interface DocumentResponse {
  id: string;
  organization_id: string;
  uploaded_by: string | null;
  filename: string;
  content_type: string;
  file_size_bytes: number;
  status: DocumentStatus;
  chunk_count: number;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

// ==========================================
// RAG Query Request
// ==========================================

export interface RAGQueryRequest {
  question: string;
  model?: string | null;
  top_k?: number;
}

// ==========================================
// Source Citation
// ==========================================

export interface SourceCitation {
  source_id: string;
  document_id: string;
  chunk_id: string;
  filename: string;
  page_number?: number | null;
  chunk_index: number;
  content: string;
  relevance_score: number;
}

// ==========================================
// RAG Query Response
// ==========================================

export interface RAGQueryResponse {
  request_id: string;
  question: string;
  answer: string;

  sources: SourceCitation[];
  cited_source_ids: string[];
  retrieved_chunks: number;

  requested_model?: string | null;
  actual_model?: string | null;

  embedding_tokens?: number;
  generation_tokens?: number;

  embedding_cost_usd?: string;
  generation_cost_usd?: string | null;
  total_cost_usd?: string | null;

  latency_ms: number;
  cache_hit?: boolean;
}

// ==========================================
// Frontend Chat Message
// ==========================================

export interface KnowledgeChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  response?: RAGQueryResponse;
}

// ==========================================
// Frontend Knowledge Statistics
// ==========================================

export interface KnowledgeStats {
  totalDocuments: number;
  readyDocuments: number;
  pendingDocuments: number;
  processingDocuments: number;
  failedDocuments: number;
  totalChunks: number;
  totalSizeBytes: number;
}

// ==========================================
// Document Chunk Response
// ==========================================

export interface DocumentChunkResponse {
  id: string;
  document_id: string;
  chunk_index: number;
  content: string;
  page_number: number | null;
  created_at: string;
}

// ==========================================
// Pagination
// ==========================================

export interface KnowledgePagination {
  limit?: number;
  offset?: number;
}