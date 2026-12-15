export type EvaluationType =
  | "llm"
  | "rag"
  | "agent"
  | "guardrail";

export type EvaluationModel =
  | "fast-model"
  | "smart-model"
  | "gemini-model";

export type EvaluationStatus =
  | "passed"
  | "failed"
  | "error";

export interface EvaluationRunRequest {
  category: EvaluationType;
  model: EvaluationModel;
}

export interface EvaluationResult {
  case_id: string;
  name: string;
  category: EvaluationType;

  status: EvaluationStatus;
  scores: Record<string, number>;

  actual_answer: string | null;

  latency_ms: number;
  total_tokens: number;
  cost_usd: number | null;

  actual_model: string | null;
  cache_hit: boolean;

  error: string | null;
}

export interface EvaluationSummary {
  total_cases: number;
  passed: number;
  failed: number;
  errors: number;

  pass_rate: number;
  average_latency_ms: number;

  total_tokens: number;
  known_cost_usd: number;
  unknown_cost_cases: number;

  average_scores: Record<string, number>;
}

export interface EvaluationHistory {
  id: string;
  category: EvaluationType;
  model: string | null;
  dataset_version: string;

  summary: EvaluationSummary;

  created_at: string;
}

export interface EvaluationRun extends EvaluationHistory {
  organization_id: string;
  user_id: string | null;

  results: EvaluationResult[];
}

export interface EvaluationRunList {
  items: EvaluationHistory[];

  total: number;
  page: number;
  page_size: number;
}