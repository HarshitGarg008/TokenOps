import { useMemo } from "react";

import {
  Activity,
  MessageSquare,
  Layers,
  Wallet,
  Timer,
  Database,
  FileSearch,
  Info,
} from "lucide-react";

import {
  calculateSessionMetrics,
  formatCost,
  formatTokens,
  formatLatency,
} from "@/lib/ragMetrics";

import type { RAGChatMessage } from "./RAGMessage";

import type { RAGQueryResponse } from "@/types/knowledge";

interface RAGSessionStatsProps {
  messages: RAGChatMessage[];
}

export default function RAGSessionStats({
  messages,
}: RAGSessionStatsProps) {
  const stats = useMemo(() => {
    const responses = messages
      .filter(
        (message) =>
          message.role === "assistant" &&
          !message.isError
      )
      .map((message) => message.response)
      .filter(
        (
          response
        ): response is RAGQueryResponse =>
          response !== undefined
      );

    return calculateSessionMetrics(responses);
  }, [messages]);

  const hasUnknownCosts =
    stats.unknownCostQueries > 0;

  const sessionCost =
    stats.totalQueries > 0 &&
    stats.unknownCostQueries === stats.totalQueries
      ? "Unavailable"
      : `${formatCost(stats.knownTotalCost)}${
          hasUnknownCosts ? "+" : ""
        }`;

  const cards = [
    {
      label: "Successful Queries",
      value: formatTokens(stats.totalQueries),
      icon: MessageSquare,
      color: "text-indigo-400",
    },
    {
      label: "Total Tokens",
      value: formatTokens(stats.totalTokens),
      icon: Layers,
      color: "text-purple-400",
    },
    {
      label: "Session Cost",
      value: sessionCost,
      icon: Wallet,
      color: "text-emerald-400",
    },
    {
      label: "Average Latency",
      value:
        stats.averageLatencyMs === null
          ? "—"
          : formatLatency(stats.averageLatencyMs),
      icon: Timer,
      color: "text-amber-400",
    },
    {
      label: "Cache Hit Rate",
      value:
        stats.totalQueries > 0
          ? `${stats.cacheHitRate.toFixed(1)}%`
          : "—",
      icon: Database,
      color: "text-cyan-400",
    },
    {
      label: "Retrieved Chunks",
      value: formatTokens(stats.retrievedChunks),
      icon: FileSearch,
      color: "text-indigo-400",
    },
  ];

  return (
    <section className="space-y-4 rounded-xl border border-slate-800 bg-[#111827] p-4">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Activity className="h-5 w-5 text-indigo-400" />

          <h2 className="font-semibold">
            Session Analytics
          </h2>
        </div>

        <span className="text-xs text-slate-500">
          Current conversation
        </span>
      </div>

      {/* Metric Cards */}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 2xl:grid-cols-6">
        {cards.map(
          ({ label, value, icon: Icon, color }) => (
            <div
              key={label}
              className="min-w-0 space-y-2 rounded-lg border border-slate-800 bg-[#090d16] p-3"
            >
              <Icon className={`h-4 w-4 ${color}`} />

              <p className="text-xs text-slate-500">
                {label}
              </p>

              <p
                className={`break-all font-mono text-lg font-semibold ${color}`}
              >
                {value}
              </p>
            </div>
          )
        )}
      </div>

      {/* Token Breakdown */}

      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 text-xs text-slate-500">
        <span>
          Embedding tokens:{" "}
          <span className="text-slate-300">
            {formatTokens(stats.embeddingTokens)}
          </span>
        </span>

        <span>
          Generation tokens:{" "}
          <span className="text-slate-300">
            {formatTokens(stats.generationTokens)}
          </span>
        </span>

        <span>
          Cited sources:{" "}
          <span className="text-slate-300">
            {stats.citedSources}
          </span>
        </span>

        <span>
          Cache hits:{" "}
          <span className="text-slate-300">
            {stats.cacheHits}
          </span>
        </span>
      </div>

      {/* Incomplete Pricing Warning */}

      {hasUnknownCosts && (
        <div className="flex items-start gap-2 rounded-md border border-amber-500/20 bg-amber-500/5 p-3">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />

          <p className="text-xs text-amber-300">
            Pricing is unavailable for{" "}
            {stats.unknownCostQueries} successful
            request(s). Session cost includes only
            requests with known pricing.
          </p>
        </div>
      )}

      <p className="text-xs text-slate-500">
        Statistics cover successful responses in this
        chat. Organization-wide usage and billing
        records are available in the analytics dashboard.
      </p>

    </section>
  );
}