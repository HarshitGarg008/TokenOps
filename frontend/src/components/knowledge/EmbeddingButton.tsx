import {
  BrainCircuit,
  Loader2,
  RefreshCw,
  CheckCircle2,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";

import {
  useEmbedDocument,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import type { DocumentResponse } from "@/types/knowledge";

interface EmbeddingButtonProps {
  document: DocumentResponse;
}

export default function EmbeddingButton({
  document,
}: EmbeddingButtonProps) {
  const { isAdmin } = useKnowledgeAccess();

  const embedMutation = useEmbedDocument();

  const isProcessing =
    embedMutation.isPending ||
    document.status === "processing";

  async function handleEmbed() {
    if (!isAdmin || isProcessing) return;

    if (
      document.status !== "pending" &&
      document.status !== "failed"
    ) {
      return;
    }

    try {
      const result = await embedMutation.mutateAsync(
        document.id
      );

      if (result.status === "ready") {
        toast.success("Embeddings generated successfully", {
          description: `${result.filename} is ready for RAG queries.`,
        });
      } else if (result.status === "failed") {
        toast.error("Embedding generation failed", {
          description:
            result.error_message ?? "Please try again.",
        });
      } else {
        toast.info("Document processing initiated");
      }
    } catch (error) {
      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : undefined;

      const status = axios.isAxiosError(error)
        ? error.response?.status
        : undefined;

      if (status === 402) {
        toast.error("Organization budget exceeded", {
          description:
            typeof detail === "string"
              ? detail
              : "Increase your budget before generating embeddings.",
        });

        return;
      }

      toast.error("Embedding request failed", {
        description:
          typeof detail === "string"
            ? detail
            : "Refresh the document status before retrying.",
      });
    }
  }

  if (!isAdmin) return null;

  if (isProcessing) {
    return (
      <Button
        variant="outline"
        size="sm"
        disabled
      >
        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
        Processing
      </Button>
    );
  }

  if (document.status === "ready") {
    return (
      <span className="inline-flex items-center gap-1 text-xs font-medium text-emerald-400">
        <CheckCircle2 className="h-4 w-4" />
        Indexed
      </span>
    );
  }

  return (
    <Button
      variant="outline"
      size="sm"
      onClick={handleEmbed}
    >
      {document.status === "failed" ? (
        <>
          <RefreshCw className="mr-2 h-4 w-4" />
          Retry
        </>
      ) : (
        <>
          <BrainCircuit className="mr-2 h-4 w-4" />
          Generate Embeddings
        </>
      )}
    </Button>
  );
}