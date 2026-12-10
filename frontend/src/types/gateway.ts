export type MessageRole = "system" | "user" | "assistant";

export interface Message {
  role: MessageRole;
  content: string;
}

export interface ChatRequest {
  model: string;
  messages: Message[];
  temperature: number;
  max_tokens: number;
}

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface ChatResponse {
  request_id: string;
  requested_model: string;
  actual_model: string;
  content: string;
  usage: TokenUsage;
  latency_ms: number;
  estimated_cost_usd: number | null;
  cache_hit: boolean;
  selected_model: string | null;
  routing_reason: string | null;
}

export interface PlaygroundMessage extends Message {
  id: string;
  metrics?: ChatResponse;
}