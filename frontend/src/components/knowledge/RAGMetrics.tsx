import { useState } from "react";

import {
  Activity,
  BrainCircuit,
  Layers,
  Wallet,
  Timer,
  Database,
  ChevronDown,
  ChevronUp,
  Copy,
  Info,
} from "lucide-react";

import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

import {
  parseCost,
  formatCost,
  formatTokens,
  formatLatency,
} from "@/lib/ragMetrics";

import type { RAGQueryResponse } from "@/types/knowledge";

interface RAGMetricsProps {
  response: RAGQueryResponse;
}

export default function RAGMetrics({
  response,
}: RAGMetricsProps) {
  const [isExpanded, setIsExpanded] =
    useState(false);

  // ==========================================
  // TOKEN METRICS
  // ==========================================

  const embeddingTokens = response.embedding_tokens ?? 0;
  const generationTokens = response.generation_tokens ?? 0;
  const totalTokens = embeddingTokens + generationTokens;

  // ==========================================
  // COST METRICS
  // ==========================================

  const embeddingCost = parseCost(
    response.embedding_cost_usd
  );

  const generationCost = parseCost(
    response.generation_cost_usd
  );

  const totalCost = parseCost(
    response.total_cost_usd
  );

  const breakdownCost =
    embeddingCost !== null &&
    generationCost !== null
      ? embeddingCost + generationCost
      : null;

  const embeddingPercentage =
    breakdownCost !== null &&
    breakdownCost > 0 &&
    embeddingCost !== null
      ? (embeddingCost / breakdownCost) * 100
      : 0;

  const generationPercentage =
    breakdownCost !== null &&
    breakdownCost > 0
      ? 100 - embeddingPercentage
      : 0;

  // ==========================================
  // REQUEST ID
  // ==========================================

  async function copyRequestId() {
    try {
      await navigator.clipboard.writeText(
        response.request_id
      );

      toast.success("Request ID copied");
    } catch {
      toast.error("Unable to copy request ID");
    }
  }

  const metrics = [
    {
      label: "Embedding Tokens",
      value: formatTokens(embeddingTokens),
      icon: Layers,
      color: "text-indigo-400",
    },
    {
      label: "Generation Tokens",
      value: formatTokens(generationTokens),
      icon: BrainCircuit,
      color: "text-purple-400",
    },
    {
      label: "Total Cost",
      value: formatCost(totalCost),
      icon: Wallet,
      color: "text-emerald-400",
    },
    {
      label: "Latency",
      value: formatLatency(
        response.latency_ms
      ),
      icon: Timer,
      color: "text-amber-400",
    },
  ];

  return (
    <div className="overflow-hidden rounded-lg border border-slate-800">

      {/* Collapsible Header */}

      <button
        type="button"
        aria-expanded={isExpanded}
        onClick={() =>
          setIsExpanded((previous) => !previous)
        }
        className="flex w-full flex-wrap items-center gap-3 p-3 text-left transition-colors hover:bg-slate-800/40"
      >
        <Activity className="h-4 w-4 text-indigo-400" />

        <span className="flex-1 text-sm font-medium">
          Response Analytics
        </span>

        {!isExpanded && (
          <div className="flex items-center gap-3 text-xs text-slate-400">
            <span>
              {formatCost(totalCost)}
            </span>

            <span>
              {formatLatency(response.latency_ms)}
            </span>
          </div>
        )}

        {response.cache_hit && (
          <Badge
            variant="outline"
            className="border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
          >
            <Database className="mr-1 h-3 w-3" />

            Cache Hit
          </Badge>
        )}

        {isExpanded ? (
          <ChevronUp className="h-4 w-4 text-slate-400" />
        ) : (
          <ChevronDown className="h-4 w-4 text-slate-400" />
        )}
      </button>

      {isExpanded && (
        <div className="space-y-5 border-t border-slate-800 p-4">

          {/* Metric Cards */}

          <div className="grid grid-cols-2 gap-3">
            {metrics.map(
              ({ label, value, icon: Icon, color }) => (
                <div
                  key={label}
                  className="min-w-0 rounded-lg border border-slate-800 bg-[#090d16] p-3"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs text-slate-500">
                      {label}
                    </span>

                    <Icon
                      className={`h-4 w-4 shrink-0 ${color}`}
                    />
                  </div>

                  <p
                    className={`mt-2 break-all font-mono text-lg font-semibold ${color}`}
                  >
                    {value}
                  </p>
                </div>
              )
            )}
          </div>

          {/* Cost Breakdown */}

          <div className="space-y-3">
            <h4 className="text-sm font-semibold">
              Cost Breakdown
            </h4>

            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">
                Embedding cost
              </span>

              <span className="font-mono text-indigo-400">
                {formatCost(embeddingCost)}
              </span>
            </div>

            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-400">
                Generation cost
              </span>

              <span className="font-mono text-emerald-400">
                {formatCost(generationCost)}
              </span>
            </div>

            {breakdownCost !== null &&
              breakdownCost > 0 && (
                <>
                  <div
                    className="flex h-2 overflow-hidden rounded-full bg-slate-800"
                    role="img"
                    aria-label={`Embedding ${embeddingPercentage.toFixed(1)} percent, generation ${generationPercentage.toFixed(1)} percent`}
                  >
                    <div
                      className="bg-indigo-500"
                      style={{
                        width: `${embeddingPercentage}%`,
                      }}
                    />

                    <div
                      className="bg-emerald-500"
                      style={{
                        width: `${generationPercentage}%`,
                      }}
                    />
                  </div>

                  <div className="flex flex-wrap justify-between gap-2 text-xs text-slate-500">
                    <span>
                      <span className="text-indigo-400">
                        ●
                      </span>{" "}
                      Embedding{" "}
                      {embeddingPercentage.toFixed(1)}%
                    </span>

                    <span>
                      <span className="text-emerald-400">
                        ●
                      </span>{" "}
                      Generation{" "}
                      {generationPercentage.toFixed(1)}%
                    </span>
                  </div>
                </>
              )}

            {totalCost === null && (
              <div className="flex items-start gap-2 rounded-md border border-amber-500/20 bg-amber-500/5 p-3">
                <Info className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />

                <p className="text-xs text-amber-300">
                  Complete pricing information is
                  unavailable for this request.
                  This does not mean the request was free.
                </p>
              </div>
            )}
          </div>

          {/* Model and Retrieval Information */}

          <div className="space-y-3 border-t border-slate-800 pt-4">
            <h4 className="text-sm font-semibold">
              Request Details
            </h4>

            {[
              {
                label: "Requested model",
                value:
                  response.requested_model ??
                  "Default",
              },
              {
                label: "Actual model",
                value:
                  response.actual_model ??
                  "Unavailable",
              },
              {
                label: "Total tokens",
                value: formatTokens(totalTokens),
              },
              {
                label: "Retrieved chunks",
                value: response.retrieved_chunks,
              },
              {
                label: "Cited sources",
                value: response.sources.filter(
                  (source) =>
                    response.cited_source_ids.includes(
                      source.source_id
                    )
                ).length,
              },
              {
                label: "Cache status",
                value: response.cache_hit
                  ? "Cache Hit"
                  : "Cache Miss",
              },
            ].map(({ label, value }) => (
              <div
                key={label}
                className="flex items-start justify-between gap-4 text-xs"
              >
                <span className="shrink-0 text-slate-500">
                  {label}
                </span>

                <span className="min-w-0 break-all text-right font-medium text-slate-300">
                  {value}
                </span>
              </div>
            ))}
          </div>

          {/* Request ID */}

          <div className="space-y-2 border-t border-slate-800 pt-4">
            <p className="text-xs text-slate-500">
              Request ID
            </p>

            <div className="flex items-center gap-2 rounded-md bg-[#090d16] p-2">
              <code className="min-w-0 flex-1 break-all text-xs text-slate-400">
                {response.request_id}
              </code>

              <Button
                variant="ghost"
                size="icon"
                className="h-7 w-7 shrink-0"
                title="Copy request ID"
                aria-label="Copy request ID"
                onClick={copyRequestId}
              >
                <Copy className="h-3.5 w-3.5" />
              </Button>
            </div>
          </div>

        </div>
      )}
    </div>
  );
}