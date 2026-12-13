import api  from "@/services/api";

import type {
  DocumentResponse,
  DocumentChunkResponse,
  KnowledgePagination,
  RAGQueryRequest,
  RAGQueryResponse,
} from "@/types/knowledge";

function getBasePath(organizationId: string) {
  return `/organizations/${organizationId}/knowledge`;
}

export const knowledgeService = {
  // ==========================================
  // Upload Document
  // ==========================================

  async uploadDocument(
    organizationId: string,
    file: File
  ): Promise<DocumentResponse> {
    const formData = new FormData();

    formData.append("file", file);

    const response = await api.post<DocumentResponse>(
      `${getBasePath(organizationId)}/documents`,
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      }
    );

    return response.data;
  },

  // ==========================================
  // List Documents
  // ==========================================

  async listDocuments(
    organizationId: string,
    pagination: KnowledgePagination = {}
  ): Promise<DocumentResponse[]> {
    const response = await api.get<DocumentResponse[]>(
      `${getBasePath(organizationId)}/documents`,
      {
        params: {
          limit: pagination.limit ?? 50,
          offset: pagination.offset ?? 0,
        },
      }
    );

    return response.data;
  },

  // ==========================================
  // Get Document
  // ==========================================

  async getDocument(
    organizationId: string,
    documentId: string
  ): Promise<DocumentResponse> {
    const response = await api.get<DocumentResponse>(
      `${getBasePath(organizationId)}/documents/${documentId}`
    );

    return response.data;
  },

  // ==========================================
  // Get Document Chunks
  // ==========================================

  async getDocumentChunks(
    organizationId: string,
    documentId: string,
    pagination: KnowledgePagination = {}
  ): Promise<DocumentChunkResponse[]> {
    const response = await api.get<DocumentChunkResponse[]>(
      `${getBasePath(organizationId)}/documents/${documentId}/chunks`,
      {
        params: {
          limit: pagination.limit ?? 50,
          offset: pagination.offset ?? 0,
        },
      }
    );

    return response.data;
  },

  // ==========================================
  // Generate Embeddings
  // ==========================================

  async embedDocument(
    organizationId: string,
    documentId: string
  ): Promise<DocumentResponse> {
    const response = await api.post<DocumentResponse>(
      `${getBasePath(organizationId)}/documents/${documentId}/embed`,
      undefined,
      {
        timeout: 180000,
      }
    );

    return response.data;
  },

  // ==========================================
  // Delete Document
  // ==========================================

  async deleteDocument(
    organizationId: string,
    documentId: string
  ): Promise<void> {
    await api.delete(
      `${getBasePath(organizationId)}/documents/${documentId}`
    );
  },

  // ==========================================
  // Query Knowledge Base
  // ==========================================

  async queryKnowledge(
    organizationId: string,
    request: RAGQueryRequest
  ): Promise<RAGQueryResponse> {
    const response = await api.post<RAGQueryResponse>(
      `${getBasePath(organizationId)}/query`,
      request,
      {
        timeout: 120000,
      }
    );

    return response.data;
  },
};