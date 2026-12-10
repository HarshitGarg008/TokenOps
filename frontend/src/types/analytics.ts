export type DecimalValue = string | number;

export interface AnalyticsSummary {
  total_requests: number;
  successful_requests: number;
  failed_requests: number;

  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_tokens: number;

  total_cost_usd: DecimalValue;
  average_cost_usd: DecimalValue | null;
  average_latency_ms: number;

  unknown_cost_requests: number;
}

export interface ModelAnalytics {
  model: string;
  total_requests: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_tokens: number;
  total_cost_usd: DecimalValue;
  average_latency_ms: number;
  unknown_cost_requests: number;
}

export interface ProviderAnalytics {
  provider: string;
  total_requests: number;
  total_tokens: number;
  total_cost_usd: DecimalValue;
  unknown_cost_requests: number;
}

export interface DailyUsage {
  date: string;
  total_requests: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  total_tokens: number;
  total_cost_usd: DecimalValue;
  unknown_cost_requests: number;
}

export interface TokenDistribution {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface LatencyAnalytics {
  average_latency_ms: number;
  min_latency_ms: number;
  max_latency_ms: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  p99_latency_ms: number;
}

export interface UsageLog {
  id: string;
  request_id: string;

  organization_id: string | null;
  team_id: string | null;

  requested_model: string;
  actual_model: string | null;
  provider: string | null;

  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;

  cost_usd: DecimalValue | null;
  latency_ms: number;

  status: string;
  error_code: string | null;
  created_at: string;

  cache_hit: boolean;

  selected_model: string | null;
  routing_reason: string | null;
}