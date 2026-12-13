import {
  useRef,
  useState,
} from "react";

import {
  Bot,
  User,
  AlertCircle,
  Copy,
} from "lucide-react";

import { toast } from "sonner";

import { Button } from "@/components/ui/button";

import CitationText from "./CitationText";
import SourceCitations from "./SourceCitations";

import type { RAGQueryResponse } from "@/types/knowledge";

import RAGMetrics from "./RAGMetrics";

export interface RAGChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  response?: RAGQueryResponse;
  isError?: boolean;
}

interface RAGMessageProps {
  message: RAGChatMessage;
}

export default function RAGMessage({
  message,
}: RAGMessageProps) {
  const isUser = message.role === "user";

  const response = message.response;

  // ==========================================
  // CITATION STATE
  // ==========================================

  const [
    expandedSourceIds,
    setExpandedSourceIds,
  ] = useState<string[]>([]);

  const sourcesRef = useRef<HTMLDivElement>(null);

  // ==========================================
  // COPY ANSWER
  // ==========================================

  async function handleCopy() {
    try {
      await navigator.clipboard.writeText(
        message.content
      );

      toast.success("Message copied");
    } catch {
      toast.error("Unable to copy message");
    }
  }

  // ==========================================
  // TOGGLE INDIVIDUAL SOURCE
  // ==========================================

  function toggleSource(sourceId: string) {
    setExpandedSourceIds((previous) =>
      previous.includes(sourceId)
        ? previous.filter(
            (id) => id !== sourceId
          )
        : [...previous, sourceId]
    );
  }

  // ==========================================
  // INLINE CITATION CLICK
  // ==========================================

  function handleCitationClick(
    sourceId: string
  ) {
    const exists = response?.sources.some(
      (source) =>
        source.source_id === sourceId
    );

    if (!exists) return;

    setExpandedSourceIds((previous) =>
      previous.includes(sourceId)
        ? previous
        : [...previous, sourceId]
    );

    sourcesRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "nearest",
    });
  }

  // ==========================================
  // EXPAND / COLLAPSE ALL
  // ==========================================

  function expandAllSources() {
    if (!response) return;

    setExpandedSourceIds(
      response.sources.map(
        (source) => source.source_id
      )
    );
  }

  function collapseAllSources() {
    setExpandedSourceIds([]);
  }

  return (
    <div
      className={`flex items-start gap-3 ${
        isUser ? "flex-row-reverse" : ""
      }`}
    >
      {/* Avatar */}

      <div className="shrink-0 rounded-lg bg-indigo-500/15 p-2">
        {isUser ? (
          <User className="h-5 w-5 text-indigo-300" />
        ) : (
          <Bot className="h-5 w-5 text-indigo-300" />
        )}
      </div>

      {/* Message Bubble */}

      <div
        className={`min-w-0 max-w-[90%] space-y-4 rounded-xl p-4 ${
          isUser
            ? "bg-indigo-600 text-white"
            : message.isError
              ? "border border-red-500/30 bg-red-500/5"
              : "w-full border border-slate-800 bg-[#0d1320]"
        }`}
      >
        {/* Error Indicator */}

        {message.isError && (
          <div className="flex items-center gap-2 text-sm font-medium text-red-400">
            <AlertCircle className="h-4 w-4" />
            Request failed
          </div>
        )}

        {/* Message Content */}

        {!isUser && response && !message.isError ? (
          <CitationText
            content={message.content}
            sources={response.sources}
            onCitationClick={handleCitationClick}
          />
        ) : (
          <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
            {message.content}
          </p>
        )}

        {/* Response Information */}

        {response && (
          <div className="space-y-4 border-t border-slate-800 pt-4">
            {/* Basic Metrics */}

            {/* Response Information */}

{response && (
  <div className="space-y-4 border-t border-slate-800 pt-4">

    {/* Expandable Source Citations */}

    <div ref={sourcesRef}>
      <SourceCitations
        sources={response.sources}
        citedSourceIds={
          response.cited_source_ids
        }
        expandedSourceIds={
          expandedSourceIds
        }
        onToggleSource={toggleSource}
        onExpandAll={expandAllSources}
        onCollapseAll={collapseAllSources}
      />
    </div>

    {/* Response Analytics */}

    <RAGMetrics response={response} />

  </div>
)}

            {/* Expandable Source Citations */}

            <div ref={sourcesRef}>
              <SourceCitations
                sources={response.sources}
                citedSourceIds={
                  response.cited_source_ids
                }
                expandedSourceIds={
                  expandedSourceIds
                }
                onToggleSource={toggleSource}
                onExpandAll={expandAllSources}
                onCollapseAll={collapseAllSources}
              />
            </div>
          </div>
        )}

        {/* Message Footer */}

        <div className="flex items-center justify-between gap-4">
          <span
            className={`text-xs ${
              isUser
                ? "text-indigo-200"
                : "text-slate-500"
            }`}
          >
            {new Date(
              message.timestamp
            ).toLocaleTimeString("en-IN", {
              hour: "2-digit",
              minute: "2-digit",
            })}
          </span>

          {!isUser && !message.isError && (
            <Button
              variant="ghost"
              size="icon"
              className="h-7 w-7"
              title="Copy answer"
              aria-label="Copy answer"
              onClick={handleCopy}
            >
              <Copy className="h-3.5 w-3.5" />
            </Button>
          )}
        </div>
      </div>
    </div>
  );
}