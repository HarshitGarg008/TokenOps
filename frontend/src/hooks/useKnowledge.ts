import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import { useAuth } from "./useAuth";

import { knowledgeService } from "@/services/knowledge";

import type {
  RAGQueryRequest,
} from "@/types/knowledge";

// ==========================================
// Organization Access
// ==========================================

export function useKnowledgeAccess() {
  const { organization } = useAuth();

  const organizationId = organization?.id ?? "";

  const hasAccess = !!organizationId;

  const isAdmin =
    hasAccess &&
    (organization?.role === "owner" ||
      organization?.role === "admin");

  return {
    organizationId,
    hasAccess,
    isAdmin,
  };
}

// ==========================================
// Query Keys
// ==========================================

export const knowledgeKeys = {
  all: (organizationId: string) =>
    ["knowledge", organizationId] as const,

  documents: (organizationId: string) =>
    ["knowledge", organizationId, "documents"] as const,

  documentList: (
    organizationId: string,
    limit: number,
    offset: number
  ) =>
    [
      "knowledge",
      organizationId,
      "documents",
      "list",
      limit,
      offset,
    ] as const,

  document: (
    organizationId: string,
    documentId: string
  ) =>
    [
      "knowledge",
      organizationId,
      "documents",
      documentId,
    ] as const,

  chunks: (
    organizationId: string,
    documentId: string,
    limit: number,
    offset: number
  ) =>
    [
      "knowledge",
      organizationId,
      "documents",
      documentId,
      "chunks",
      limit,
      offset,
    ] as const,
};

// ==========================================
// List Documents
// ==========================================

export function useDocuments(
  limit = 50,
  offset = 0
) {
  const { organizationId, hasAccess } =
    useKnowledgeAccess();

  return useQuery({
    queryKey: knowledgeKeys.documentList(
      organizationId,
      limit,
      offset
    ),

    queryFn: () =>
      knowledgeService.listDocuments(
        organizationId,
        { limit, offset }
      ),

    enabled: hasAccess,

    staleTime: 10000,

    refetchInterval: (query) => {
      const documents = query.state.data;

      const isProcessing = documents?.some(
        (document) => document.status === "processing"
      );

      return isProcessing ? 3000 : 30000;
    },
  });
}

// ==========================================
// Get Single Document
// ==========================================

export function useDocument(documentId: string) {
  const { organizationId, hasAccess } =
    useKnowledgeAccess();

  return useQuery({
    queryKey: knowledgeKeys.document(
      organizationId,
      documentId
    ),

    queryFn: () =>
      knowledgeService.getDocument(
        organizationId,
        documentId
      ),

    enabled: hasAccess && !!documentId,

    staleTime: 10000,

    refetchInterval: (query) =>
      query.state.data?.status === "processing"
        ? 3000
        : false,
  });
}

// ==========================================
// Get Document Chunks
// ==========================================

export function useDocumentChunks(
  documentId: string,
  limit = 50,
  offset = 0
) {
  const { organizationId, isAdmin } =
    useKnowledgeAccess();

  return useQuery({
    queryKey: knowledgeKeys.chunks(
      organizationId,
      documentId,
      limit,
      offset
    ),

    queryFn: () =>
      knowledgeService.getDocumentChunks(
        organizationId,
        documentId,
        { limit, offset }
      ),

    enabled: isAdmin && !!documentId,

    staleTime: 30000,
  });
}

// ==========================================
// Upload Document
// ==========================================

export function useUploadDocument() {
  const { organizationId, isAdmin } =
    useKnowledgeAccess();

  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (file: File) => {
      if (!isAdmin) {
        throw new Error("Administrator access required.");
      }

      return knowledgeService.uploadDocument(
        organizationId,
        file
      );
    },

    retry: false,

    onSuccess: (document) => {
      void queryClient.invalidateQueries({
        queryKey: knowledgeKeys.documents(
          document.organization_id
        ),
      });
    },
  });
}

// ==========================================
// Generate Embeddings
// ==========================================

export function useEmbedDocument() {
  const { organizationId, isAdmin } =
    useKnowledgeAccess();

  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: string) => {
      if (!isAdmin) {
        throw new Error("Administrator access required.");
      }

      return knowledgeService.embedDocument(
        organizationId,
        documentId
      );
    },

    retry: false,

    onMutate: () => ({ organizationId }),

    onSettled: (_data, _error, _documentId, context) => {
      if (!context) return;

      void queryClient.invalidateQueries({
        queryKey: knowledgeKeys.documents(
          context.organizationId
        ),
      });
    },
  });
}

// ==========================================
// Delete Document
// ==========================================

export function useDeleteDocument() {
  const { organizationId, isAdmin } =
    useKnowledgeAccess();

  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (documentId: string) => {
      if (!isAdmin) {
        throw new Error("Administrator access required.");
      }

      return knowledgeService.deleteDocument(
        organizationId,
        documentId
      );
    },

    retry: false,

    onMutate: () => ({ organizationId }),

    onSuccess: (_data, documentId, context) => {
      if (!context) return;

      queryClient.removeQueries({
        queryKey: knowledgeKeys.document(
          context.organizationId,
          documentId
        ),
      });

      void queryClient.invalidateQueries({
        queryKey: knowledgeKeys.documents(
          context.organizationId
        ),
      });
    },
  });
}

// ==========================================
// Query Knowledge Base
// ==========================================

export function useQueryKnowledge() {
  const { organizationId, isAdmin } =
    useKnowledgeAccess();

  return useMutation({
    mutationFn: (request: RAGQueryRequest) => {
      if (!isAdmin) {
        throw new Error("Administrator access required.");
      }

      const question = request.question.trim();

      if (!question) {
        throw new Error("Question cannot be empty.");
      }

      if (question.length > 2000) {
        throw new Error(
          "Question cannot exceed 2000 characters."
        );
      }

      return knowledgeService.queryKnowledge(
        organizationId,
        {
          ...request,
          question,
        }
      );
    },

    retry: false,
  });
}