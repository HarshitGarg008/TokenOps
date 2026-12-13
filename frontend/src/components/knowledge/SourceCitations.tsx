import {
  BookOpen,
  ChevronsDown,
  ChevronsUp,
  FileSearch,
} from "lucide-react";

import { Button } from "@/components/ui/button";

import SourceCitationCard from "./SourceCitationCard";

import type { SourceCitation } from "@/types/knowledge";

interface SourceCitationsProps {
  sources: SourceCitation[];
  citedSourceIds: string[];
  expandedSourceIds: string[];
  onToggleSource: (sourceId: string) => void;
  onExpandAll: () => void;
  onCollapseAll: () => void;
}

export default function SourceCitations({
  sources,
  citedSourceIds,
  expandedSourceIds,
  onToggleSource,
  onExpandAll,
  onCollapseAll,
}: SourceCitationsProps) {
  const citedSet = new Set(citedSourceIds);

  const expandedSet = new Set(expandedSourceIds);

  const citedCount = sources.filter((source) =>
    citedSet.has(source.source_id)
  ).length;

  const retrievedCount = sources.length;

  const allExpanded =
    sources.length > 0 &&
    sources.every((source) =>
      expandedSet.has(source.source_id)
    );

  // Display cited sources first while preserving
  // the original retrieval order within each group.

  const sortedSources = [
    ...sources.filter((source) =>
      citedSet.has(source.source_id)
    ),
    ...sources.filter(
      (source) => !citedSet.has(source.source_id)
    ),
  ];

  if (sources.length === 0) {
    return (
      <div className="flex items-center gap-2 rounded-lg border border-slate-800 bg-[#090d16] p-3">
        <FileSearch className="h-4 w-4 shrink-0 text-slate-500" />

        <p className="text-xs text-slate-500">
          No source references were returned for this answer.
        </p>
      </div>
    );
  }

  return (
    <section className="space-y-3">
      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <BookOpen className="h-4 w-4 text-indigo-400" />

            <h3 className="text-sm font-semibold">
              Source References
            </h3>
          </div>

          <p className="mt-1 text-xs text-slate-500">
            {citedCount} cited · {retrievedCount} retrieved
          </p>
        </div>

        <Button
          variant="ghost"
          size="sm"
          className="text-xs"
          onClick={
            allExpanded
              ? onCollapseAll
              : onExpandAll
          }
        >
          {allExpanded ? (
            <>
              <ChevronsUp className="mr-1 h-4 w-4" />
              Collapse All
            </>
          ) : (
            <>
              <ChevronsDown className="mr-1 h-4 w-4" />
              Expand All
            </>
          )}
        </Button>
      </div>

      {/* Source Cards */}

      <div className="space-y-2">
        {sortedSources.map((source) => (
          <SourceCitationCard
            key={source.source_id}
            source={source}
            isCited={citedSet.has(source.source_id)}
            isExpanded={expandedSet.has(
              source.source_id
            )}
            onToggle={() =>
              onToggleSource(source.source_id)
            }
          />
        ))}
      </div>

      <p className="text-xs leading-relaxed text-slate-500">
        Cited sources are referenced in the generated
        answer. Other retrieved sources were returned
        by the knowledge retrieval engine.
      </p>
    </section>
  );
}