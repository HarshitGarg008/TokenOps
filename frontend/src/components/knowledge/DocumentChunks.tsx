import { useState } from "react";

import {
  Layers,
  Loader2,
  ChevronLeft,
  ChevronRight,
  X,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";

import {
  useDocumentChunks,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import type { DocumentResponse } from "@/types/knowledge";

const PAGE_SIZE = 10;

interface DocumentChunksProps {
  document: DocumentResponse;
  onClose: () => void;
}

export default function DocumentChunks({
  document,
  onClose,
}: DocumentChunksProps) {
  const [page, setPage] = useState(0);

  const { isAdmin } = useKnowledgeAccess();

  const chunksQuery = useDocumentChunks(
    document.id,
    PAGE_SIZE,
    page * PAGE_SIZE
  );

  const chunks = chunksQuery.data ?? [];

  if (!isAdmin) return null;

  return (
    <Card className="space-y-5 p-6">
      {/* Header */}

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="rounded-lg bg-indigo-500/10 p-3">
            <Layers className="h-6 w-6 text-indigo-400" />
          </div>

          <div>
            <h2 className="text-lg font-semibold">
              Document Chunks
            </h2>

            <p className="text-sm text-muted-foreground">
              {document.filename} · {document.chunk_count} chunks
            </p>
          </div>
        </div>

        <Button
          variant="ghost"
          size="icon"
          aria-label="Close document chunks"
          onClick={onClose}
        >
          <X className="h-5 w-5" />
        </Button>
      </div>

      {/* Loading State */}

      {chunksQuery.isLoading ? (
        <div className="flex justify-center py-10">
          <Loader2 className="h-8 w-8 animate-spin text-indigo-400" />
        </div>
      ) : chunksQuery.isError ? (
        <div className="flex flex-col items-center gap-3 py-10">
          <AlertCircle className="h-8 w-8 text-red-400" />

          <p className="text-sm">
            Unable to load document chunks.
          </p>

          <Button
            variant="outline"
            onClick={() => chunksQuery.refetch()}
          >
            <RefreshCw className="mr-2 h-4 w-4" />
            Retry
          </Button>
        </div>
      ) : chunks.length === 0 ? (
        <div className="py-10 text-center">
          <Layers className="mx-auto mb-3 h-10 w-10 text-muted-foreground" />

          <p className="text-sm text-muted-foreground">
            No chunks available on this page.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {chunks.map((chunk) => (
            <div
              key={chunk.id}
              className="space-y-3 rounded-lg border p-4"
            >
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="outline">
                  Chunk #{chunk.chunk_index + 1}
                </Badge>

                {chunk.page_number != null && (
                  <Badge variant="secondary">
                    Page {chunk.page_number}
                  </Badge>
                )}

                <span className="ml-auto text-xs text-muted-foreground">
                  {chunk.content.length} characters
                </span>
              </div>

              <div className="max-h-64 overflow-y-auto rounded-lg bg-muted/30 p-3">
                <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                  {chunk.content}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Pagination */}

      <div className="flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          Page {page + 1} · {chunks.length} chunks
        </p>

        <div className="flex gap-2">
          <Button
            variant="outline"
            size="icon"
            aria-label="Previous chunk page"
            disabled={
              page === 0 || chunksQuery.isFetching
            }
            onClick={() => setPage(page - 1)}
          >
            <ChevronLeft className="h-4 w-4" />
          </Button>

          <Button
            variant="outline"
            size="icon"
            aria-label="Next chunk page"
            disabled={
              (page + 1) * PAGE_SIZE >= document.chunk_count ||
              chunksQuery.isFetching ||
              chunksQuery.isError
            }
            onClick={() => setPage(page + 1)}
          >
            <ChevronRight className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </Card>
  );
}