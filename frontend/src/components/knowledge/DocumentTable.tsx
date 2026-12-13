import { useState } from "react";

import {
  FileText,
  Trash2,
  Loader2,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  Layers,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";

import EmbeddingButton from "./EmbeddingButton";
import DocumentChunks from "./DocumentChunks";
import DocumentStatus from "./DocumentStatus";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";

import {
  useDeleteDocument,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import type { DocumentResponse } from "@/types/knowledge";

interface DocumentTableProps {
  documents: DocumentResponse[];
  isLoading: boolean;
  isFetching: boolean;
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  onRefresh: () => void;
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) {
    return `${bytes} B`;
  }

  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(2)} KB`;
  }

  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function DocumentTable({
  documents,
  isLoading,
  isFetching,
  page,
  pageSize,
  onPageChange,
  onRefresh,
}: DocumentTableProps) {
  const { isAdmin } = useKnowledgeAccess();

  const deleteMutation = useDeleteDocument();

  const [deletingId, setDeletingId] = useState<
    string | null
  >(null);

  // ==========================================
  // DOCUMENT CHUNK INSPECTOR STATE
  // ==========================================

  const [selectedDocumentId, setSelectedDocumentId] =
    useState<string | null>(null);

  const selectedDocument = documents.find(
    (document) => document.id === selectedDocumentId
  );

  // ==========================================
  // DELETE DOCUMENT
  // ==========================================

  async function handleDelete(
    document: DocumentResponse
  ) {
    if (
      !isAdmin ||
      deleteMutation.isPending ||
      document.status === "processing"
    ) {
      return;
    }

    const confirmed = window.confirm(
      `Delete "${document.filename}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    setDeletingId(document.id);

    try {
      await deleteMutation.mutateAsync(document.id);

      // Close the inspector if its document was deleted.

      if (selectedDocumentId === document.id) {
        setSelectedDocumentId(null);
      }

      toast.success("Document deleted successfully");

      if (documents.length === 1 && page > 0) {
        onPageChange(page - 1);
      }
    } catch (error) {
      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      toast.error("Unable to delete document", {
        description:
          typeof detail === "string"
            ? detail
            : "Please try again.",
      });
    } finally {
      setDeletingId(null);
    }
  }

  // ==========================================
  // PAGINATION
  // ==========================================

  function handlePageChange(nextPage: number) {
    setSelectedDocumentId(null);
    onPageChange(nextPage);
  }

  return (
    <>
      <Card className="p-6">
        {/* Header */}

        <div className="mb-5 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold">
              Documents
            </h2>

            <p className="text-sm text-muted-foreground">
              Manage your organization's knowledge documents.
            </p>
          </div>

          <Button
            variant="outline"
            size="icon"
            onClick={onRefresh}
            disabled={isFetching}
            aria-label="Refresh documents"
          >
            <RefreshCw
              className={`h-4 w-4 ${
                isFetching ? "animate-spin" : ""
              }`}
            />
          </Button>
        </div>

        {/* Loading State */}

        {isLoading ? (
          <div className="flex justify-center py-12">
            <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
        ) : documents.length === 0 ? (
          <div className="flex flex-col items-center py-12">
            <FileText className="mb-3 h-12 w-12 text-muted-foreground" />

            <p className="font-medium">
              No documents found
            </p>

            <p className="text-sm text-muted-foreground">
              {page === 0
                ? "Upload your first knowledge document."
                : "There are no documents on this page."}
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <Table>
              {/* Table Header */}

              <TableHeader>
                <TableRow>
                  <TableHead>Document</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Size</TableHead>
                  <TableHead>Chunks</TableHead>
                  <TableHead>Uploaded</TableHead>

                  {isAdmin && (
                    <TableHead>Embeddings</TableHead>
                  )}

                  {isAdmin && (
                    <TableHead className="text-right">
                      Actions
                    </TableHead>
                  )}
                </TableRow>
              </TableHeader>

              {/* Table Body */}

              <TableBody>
                {documents.map((document) => (
                  <TableRow key={document.id}>
                    {/* Document Details */}

                    <TableCell>
                      <div className="flex items-center gap-3">
                        <FileText className="h-5 w-5 shrink-0 text-primary" />

                        <div className="min-w-0">
                          <p
                            className="max-w-[240px] truncate font-medium"
                            title={document.filename}
                          >
                            {document.filename}
                          </p>

                          <p className="text-xs text-muted-foreground">
                            {document.content_type}
                          </p>

                          {document.error_message && (
                            <p
                              className="max-w-[240px] truncate text-xs text-red-500"
                              title={document.error_message}
                            >
                              {document.error_message}
                            </p>
                          )}
                        </div>
                      </div>
                    </TableCell>

                    {/* Document Status */}

                    <TableCell>
                      <DocumentStatus
                        status={document.status}
                      />
                    </TableCell>

                    {/* File Size */}

                    <TableCell>
                      {formatFileSize(
                        document.file_size_bytes
                      )}
                    </TableCell>

                    {/* Chunk Count */}

                    <TableCell>
                      {document.chunk_count}
                    </TableCell>

                    {/* Upload Date */}

                    <TableCell>
                      {formatDate(document.created_at)}
                    </TableCell>

                    {/* Embedding Controls */}

                    {isAdmin && (
                      <TableCell>
                        <EmbeddingButton
                          document={document}
                        />
                      </TableCell>
                    )}

                    {/* Administrator Actions */}

                    {isAdmin && (
                      <TableCell className="text-right">
                        <div className="flex items-center justify-end gap-2">
                          {/* View Chunks */}

                          <Button
                            variant="ghost"
                            size="icon"
                            title="View document chunks"
                            aria-label={`View chunks for ${document.filename}`}
                            disabled={
                              document.chunk_count === 0 ||
                              deletingId === document.id
                            }
                            onClick={() =>
                              setSelectedDocumentId(
                                document.id
                              )
                            }
                          >
                            <Layers className="h-4 w-4 text-indigo-400" />
                          </Button>

                          {/* Delete Document */}

                          <Button
                            variant="ghost"
                            size="icon"
                            title="Delete document"
                            aria-label={`Delete ${document.filename}`}
                            disabled={
                              deleteMutation.isPending ||
                              document.status === "processing"
                            }
                            onClick={() =>
                              handleDelete(document)
                            }
                          >
                            {deletingId === document.id ? (
                              <Loader2 className="h-4 w-4 animate-spin" />
                            ) : (
                              <Trash2 className="h-4 w-4 text-red-500" />
                            )}
                          </Button>
                        </div>
                      </TableCell>
                    )}
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}

        {/* Pagination */}

        <div className="mt-5 flex items-center justify-between">
          <p className="text-sm text-muted-foreground">
            Page {page + 1}
            {" · "}
            {documents.length} documents
          </p>

          <div className="flex gap-2">
            <Button
              variant="outline"
              size="icon"
              aria-label="Previous page"
              disabled={page === 0 || isFetching}
              onClick={() =>
                handlePageChange(page - 1)
              }
            >
              <ChevronLeft className="h-4 w-4" />
            </Button>

            <Button
              variant="outline"
              size="icon"
              aria-label="Next page"
              disabled={
                documents.length < pageSize ||
                isFetching
              }
              onClick={() =>
                handlePageChange(page + 1)
              }
            >
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      </Card>

      {/* ==========================================
          DOCUMENT CHUNK INSPECTOR
          ========================================== */}

      {isAdmin && selectedDocument && (
        <DocumentChunks
          key={selectedDocument.id}
          document={selectedDocument}
          onClose={() =>
            setSelectedDocumentId(null)
          }
        />
      )}
    </>
  );
}