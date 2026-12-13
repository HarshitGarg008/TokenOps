import { describe, expect, it } from "vitest";

import {
  parseCost,
  formatCost,
  formatTokens,
  formatLatency,
  calculateSessionMetrics,
} from "@/lib/ragMetrics";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

describe("parseCost", () => {
  it("parses decimal strings", () => {
    expect(parseCost("0.0012")).toBe(0.0012);
  });

  it("accepts numeric values", () => {
    expect(parseCost(0.25)).toBe(0.25);
  });

  it("accepts zero", () => {
    expect(parseCost("0")).toBe(0);
    expect(parseCost(0)).toBe(0);
  });

  it.each([
    null,
    undefined,
    "",
    " ",
    "invalid",
    "NaN",
    "Infinity",
    -1,
    "-0.01",
    Infinity,
    NaN,
  ])("rejects invalid cost: %s", (value) => {
    expect(parseCost(value)).toBeNull();
  });
});

describe("formatCost", () => {
  it("formats zero cost", () => {
    expect(formatCost(0)).toBe("$0.00");
  });

  it("formats regular costs", () => {
    expect(formatCost(1.25)).toBe("$1.2500");
  });

  it("formats small costs", () => {
    expect(formatCost(0.000123)).toBe("$0.000123");
  });

  it("formats very small costs", () => {
    expect(formatCost(0.0000001234))
      .toBe("$0.0000001234");
  });

  it("handles unavailable pricing", () => {
    expect(formatCost(null)).toMatch(/unavailable/i);
  });
});

describe("formatTokens", () => {
  it("formats zero tokens", () => {
    expect(formatTokens(0)).toBe("0");
  });

  it("formats thousands", () => {
    expect(formatTokens(12500)).toBe("12,500");
  });

  it("formats millions", () => {
    expect(formatTokens(1000000)).toBe("1,000,000");
  });
});

describe("formatLatency", () => {
  it("formats milliseconds", () => {
    expect(formatLatency(250)).toBe("250 ms");
  });

  it("formats seconds", () => {
    expect(formatLatency(1500)).toBe("1.50 s");
  });

  it("handles invalid latency", () => {
    expect(formatLatency(-1)).toMatch(/unavailable/i);
  });
});

describe("calculateSessionMetrics", () => {
  it("handles an empty session", () => {
    const result = calculateSessionMetrics([]);

    expect(result.totalQueries).toBe(0);
    expect(result.totalTokens).toBe(0);
    expect(result.knownTotalCost).toBe(0);
    expect(result.averageLatencyMs).toBeNull();
    expect(result.cacheHits).toBe(0);
  });

  it("aggregates token counts", () => {
    const result = calculateSessionMetrics([
      createRAGResponse(),
      createRAGResponse({
        embedding_tokens: 30,
        generation_tokens: 200,
      }),
    ]);

    expect(result.totalQueries).toBe(2);
    expect(result.embeddingTokens).toBe(50);
    expect(result.generationTokens).toBe(300);
    expect(result.totalTokens).toBe(350);
  });

  it("handles missing token counts", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({
        embedding_tokens: undefined,
        generation_tokens: undefined,
      }),
    ]);

    expect(result.totalTokens).toBe(0);
    expect(Number.isNaN(result.totalTokens)).toBe(false);
  });

  it("aggregates known costs", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({
        total_cost_usd: "0.001",
      }),
      createRAGResponse({
        total_cost_usd: "0.002",
      }),
    ]);

    expect(result.knownTotalCost).toBeCloseTo(0.003);
  });

  it("tracks unknown pricing", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({
        total_cost_usd: null,
      }),
      createRAGResponse({
        total_cost_usd: "0.001",
      }),
    ]);

    expect(result.unknownCostQueries).toBe(1);
    expect(result.knownTotalCost).toBeCloseTo(0.001);
  });

  it("calculates average latency", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({ latency_ms: 1000 }),
      createRAGResponse({ latency_ms: 2000 }),
    ]);

    expect(result.averageLatencyMs).toBe(1500);
  });

  it("ignores invalid latency values", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({ latency_ms: -1 }),
      createRAGResponse({ latency_ms: 1000 }),
    ]);

    expect(result.averageLatencyMs).toBe(1000);
  });

  it("calculates cache hit rate", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({ cache_hit: true }),
      createRAGResponse({ cache_hit: false }),
      createRAGResponse({ cache_hit: true }),
      createRAGResponse({ cache_hit: false }),
    ]);

    expect(result.cacheHits).toBe(2);
    expect(result.cacheHitRate).toBe(50);
  });

  it("aggregates retrieved chunks", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({ retrieved_chunks: 3 }),
      createRAGResponse({ retrieved_chunks: 5 }),
    ]);

    expect(result.retrievedChunks).toBe(8);
  });

  it("counts only valid cited sources", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({
        cited_source_ids: ["S1", "S99", "S1"],
      }),
    ]);

    expect(result.citedSources).toBe(1);
  });

  it("handles responses without sources", () => {
    const result = calculateSessionMetrics([
      createRAGResponse({
        sources: [],
        cited_source_ids: [],
        retrieved_chunks: 0,
      }),
    ]);

    expect(result.citedSources).toBe(0);
    expect(result.retrievedChunks).toBe(0);
  });
});