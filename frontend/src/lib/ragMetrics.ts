import type { RAGQueryResponse } from "@/types/knowledge";

export function parseCost(
  value: string | number | null | undefined
): number | null {
  if (
    value == null ||
    (typeof value === "string" && !value.trim())
  ) {
    return null;
  }

  const parsed = Number(value);

  if (!Number.isFinite(parsed) || parsed < 0) {
    return null;
  }

  return parsed;
}

export function formatCost(
  value: string | number | null | undefined
): string {
  const cost = parseCost(value);

  if (cost === null) {
    return "Unavailable";
  }

  if (cost === 0) {
    return "$0.00";
  }

  if (cost < 0.000001) {
    return `$${cost.toFixed(10)}`;
  }

  if (cost < 0.01) {
    return `$${cost.toFixed(6)}`;
  }

  return `$${cost.toFixed(4)}`;
}

export function formatTokens(tokens: number): string {
  return new Intl.NumberFormat("en-US").format(tokens);
}

export function formatLatency(latencyMs: number): string {
  if (
    !Number.isFinite(latencyMs) ||
    latencyMs < 0
  ) {
    return "Unavailable";
  }

  if (latencyMs < 1000) {
    return `${Math.round(latencyMs)} ms`;
  }

  return `${(latencyMs / 1000).toFixed(2)} s`;
}

export interface RAGSessionMetrics {
  totalQueries: number;

  embeddingTokens: number;
  generationTokens: number;
  totalTokens: number;

  knownTotalCost: number;
  unknownCostQueries: number;

  averageLatencyMs: number | null;

  cacheHits: number;
  cacheHitRate: number;

  retrievedChunks: number;
  citedSources: number;
}

export function calculateSessionMetrics(
  responses: RAGQueryResponse[]
): RAGSessionMetrics {
  let embeddingTokens = 0;
  let generationTokens = 0;

  let knownTotalCost = 0;
  let unknownCostQueries = 0;

  let totalLatencyMs = 0;
  let validLatencyCount = 0;

  let cacheHits = 0;
  let retrievedChunks = 0;
  let citedSources = 0;

  for (const response of responses) {
  embeddingTokens += response.embedding_tokens ?? 0;
  generationTokens += response.generation_tokens ?? 0;

    const cost = parseCost(response.total_cost_usd);

    if (cost === null) {
      unknownCostQueries++;
    } else {
      knownTotalCost += cost;
    }

    if (
      Number.isFinite(response.latency_ms) &&
      response.latency_ms >= 0
    ) {
      totalLatencyMs += response.latency_ms;
      validLatencyCount++;
    }

    if (response.cache_hit) {
      cacheHits++;
    }

    retrievedChunks += response.retrieved_chunks;

    const citedIds = new Set(
      response.cited_source_ids
    );

    citedSources += response.sources.filter(
      (source) => citedIds.has(source.source_id)
    ).length;
  }

  const totalQueries = responses.length;

  return {
    totalQueries,

    embeddingTokens,
    generationTokens,

    totalTokens:
      embeddingTokens + generationTokens,

    knownTotalCost,
    unknownCostQueries,

    averageLatencyMs:
      validLatencyCount > 0
        ? totalLatencyMs / validLatencyCount
        : null,

    cacheHits,

    cacheHitRate:
      totalQueries > 0
        ? (cacheHits / totalQueries) * 100
        : 0,

    retrievedChunks,
    citedSources,
  };
}