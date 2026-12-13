import { useState } from "react";

import {
  Database,
  AlertCircle,
  RefreshCw,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

import {
  useDocuments,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import DocumentUpload from "@/components/knowledge/DocumentUpload";
import KnowledgeStats from "@/components/knowledge/KnowledgeStats";
import DocumentTable from "@/components/knowledge/DocumentTable";

const PAGE_SIZE = 20;

function KnowledgeBaseContent() {
  const [page, setPage] = useState(0);

  const { isAdmin } = useKnowledgeAccess();

  const documentsQuery = useDocuments(
    PAGE_SIZE,
    page * PAGE_SIZE
  );

  const documents = documentsQuery.data ?? [];

  return (
    <div className="space-y-6">
      {/* Page Header */}

      <div className="flex items-center gap-3">
        <div className="rounded-xl bg-primary/10 p-3">
          <Database className="h-7 w-7 text-primary" />
        </div>

        <div>
          <h1 className="text-2xl font-bold">
            Knowledge Base
          </h1>

          <p className="text-sm text-muted-foreground">
            Manage enterprise documents and vector embeddings.
          </p>
        </div>
      </div>

      {/* Statistics */}

      {documentsQuery.isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {Array.from({ length: 6 }).map((_, index) => (
            <Skeleton
              key={index}
              className="h-28 rounded-xl"
            />
          ))}
        </div>
      ) : !documentsQuery.isError ? (
        <section className="space-y-2">
          <p className="text-xs text-muted-foreground">
            Statistics for the current document page
          </p>

          <KnowledgeStats documents={documents} />
        </section>
      ) : null}

      {/* Document Upload */}

      {isAdmin && <DocumentUpload />}

      {/* Error State */}

      {documentsQuery.isError ? (
        <Card className="p-8">
          <div className="flex flex-col items-center gap-3">
            <AlertCircle className="h-10 w-10 text-red-500" />

            <h2 className="font-semibold">
              Unable to load documents
            </h2>

            <p className="text-sm text-muted-foreground">
              Please check your connection and try again.
            </p>

            <Button
              variant="outline"
              onClick={() => documentsQuery.refetch()}
            >
              <RefreshCw className="mr-2 h-4 w-4" />
              Retry
            </Button>
          </div>
        </Card>
      ) : (
        <DocumentTable
          documents={documents}
          isLoading={documentsQuery.isLoading}
          isFetching={documentsQuery.isFetching}
          page={page}
          pageSize={PAGE_SIZE}
          onPageChange={setPage}
          onRefresh={() => {
            void documentsQuery.refetch();
          }}
        />
      )}
    </div>
  );
}

export default function KnowledgeBase() {
  const { organizationId, hasAccess } =
    useKnowledgeAccess();

  if (!hasAccess) {
    return (
      <Card className="p-10 text-center">
        <Database className="mx-auto mb-4 h-12 w-12 text-muted-foreground" />

        <h2 className="text-lg font-semibold">
          No organization selected
        </h2>

        <p className="mt-2 text-sm text-muted-foreground">
          Select an organization to access its knowledge base.
        </p>
      </Card>
    );
  }

  return (
    // Whenever the user switches organizations, React remounts the page content.
    <KnowledgeBaseContent key={organizationId} />
  );
}