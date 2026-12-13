import type { SourceCitation } from "@/types/knowledge";

interface CitationTextProps {
  content: string;
  sources: SourceCitation[];
  onCitationClick: (sourceId: string) => void;
}

const CITATION_PATTERN = /(\[S\d+\])/g;

export default function CitationText({
  content,
  sources,
  onCitationClick,
}: CitationTextProps) {
  const sourceMap = new Map(
    sources.map((source) => [
      source.source_id,
      source,
    ])
  );

  const parts = content.split(CITATION_PATTERN);

  return (
    <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
      {parts.map((part, index) => {
        const match = part.match(/^\[(S\d+)\]$/);

        if (!match) {
          return (
            <span key={index}>
              {part}
            </span>
          );
        }

        const sourceId = match[1];

        const source = sourceMap.get(sourceId);

        // Do not create clickable citations
        // for nonexistent source references.

        if (!source) {
          return (
            <span
              key={index}
              className="text-slate-500"
              title="Source reference unavailable"
            >
              {part}
            </span>
          );
        }

        return (
          <button
            key={index}
            type="button"
            title={`View source: ${source.filename}`}
            aria-label={`View citation ${sourceId}: ${source.filename}`}
            onClick={() =>
              onCitationClick(sourceId)
            }
            className="mx-0.5 inline-flex cursor-pointer rounded border border-indigo-500/30 bg-indigo-500/10 px-1.5 py-0.5 align-baseline text-xs font-semibold text-indigo-400 transition-colors hover:border-indigo-400 hover:bg-indigo-500/20 hover:text-indigo-300"
          >
            {part}
          </button>
        );
      })}
    </div>
  );
}