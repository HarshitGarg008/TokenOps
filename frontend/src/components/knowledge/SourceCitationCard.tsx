import {
  FileText,
  ChevronDown,
  ChevronUp,
  Copy,
  CheckCircle2,
  Layers,
} from "lucide-react";

import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

import type { SourceCitation } from "@/types/knowledge";

interface SourceCitationCardProps {
  source: SourceCitation;
  isCited: boolean;
  isExpanded: boolean;
  onToggle: () => void;
}

export default function SourceCitationCard({
  source,
  isCited,
  isExpanded,
  onToggle,
}: SourceCitationCardProps) {
  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(
        source.content
      );

      toast.success("Source content copied");
    } catch {
      toast.error("Unable to copy source content");
    }
  }

  return (
    <div
      className={`overflow-hidden rounded-lg border transition-colors ${
        isExpanded
          ? "border-indigo-500/40"
          : "border-slate-800"
      }`}
    >
      {/* Source Header */}

      <button
        type="button"
        onClick={onToggle}
        aria-expanded={isExpanded}
        className="flex w-full items-center gap-3 p-3 text-left transition-colors hover:bg-slate-800/40"
      >
        <div className="shrink-0 rounded-md bg-indigo-500/10 p-2">
          <FileText className="h-4 w-4 text-indigo-400" />
        </div>

        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <span className="shrink-0 text-xs font-semibold text-indigo-400">
              [{source.source_id}]
            </span>

            <span
              className="truncate text-sm font-medium"
              title={source.filename}
            >
              {source.filename}
            </span>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-slate-500">
            <span>
              Chunk {source.chunk_index + 1}
            </span>

            {source.page_number != null && (
              <>
                <span>·</span>

                <span>
                  Page {source.page_number}
                </span>
              </>
            )}
          </div>
        </div>

        {/* Citation Status */}

        {isCited ? (
          <Badge
            variant="outline"
            className="shrink-0 border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
          >
            <CheckCircle2 className="mr-1 h-3 w-3" />
            Cited
          </Badge>
        ) : (
          <Badge
            variant="outline"
            className="shrink-0 border-slate-700 text-slate-400"
          >
            Retrieved
          </Badge>
        )}

        {isExpanded ? (
          <ChevronUp className="h-4 w-4 shrink-0 text-slate-400" />
        ) : (
          <ChevronDown className="h-4 w-4 shrink-0 text-slate-400" />
        )}
      </button>

      {/* Expanded Source Content */}

      {isExpanded && (
        <div className="space-y-3 border-t border-slate-800 p-3">
          {/* Metadata */}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs text-slate-500">
                Relevance Score
              </p>

              <p className="mt-1 font-mono text-sm font-medium text-indigo-400">
                {Number.isFinite(source.relevance_score)
                  ? source.relevance_score.toFixed(6)
                  : "N/A"}
              </p>
            </div>

            <Button
              variant="outline"
              size="sm"
              onClick={handleCopy}
            >
              <Copy className="mr-2 h-3.5 w-3.5" />
              Copy Source
            </Button>
          </div>

          {/* Original Document Content */}

          <div className="rounded-lg border border-slate-800 bg-[#090d16] p-4">
            <div className="mb-3 flex items-center gap-2">
              <Layers className="h-4 w-4 text-indigo-400" />

              <p className="text-xs font-medium text-slate-400">
                Retrieved Document Content
              </p>
            </div>

            <div className="max-h-64 overflow-y-auto">
              <p className="whitespace-pre-wrap break-words text-sm leading-relaxed text-slate-300">
                {source.content}
              </p>
            </div>
          </div>

          {/* Footer */}

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
            <span>
              {source.content.length} characters
            </span>

            <span>
              Source ID: {source.source_id}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}