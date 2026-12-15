export interface AgentRun {
  run_id: string;
  thread_id: string;
  objective: string;
  status: string;
  final_response: string | null;
  step_count: number;
  max_steps: number;
  requires_approval: boolean;
  metrics: { total_tokens: number; total_cost_microusd: number; unknown_cost_calls: number; total_node_latency_ms: number; execution_latency_ms: number | null };
  execution_steps: { step_number: number; agent_name: string; status: string; latency_ms: number }[];
  routing_decisions: { next_agent: string; reason: string; strategy: string }[];
  errors: { agent: string; message: string }[];
  tools?: { execution_id: string; tool_name: string; success: boolean; reused: boolean }[];
  next_nodes?: string[];
}
export interface AgentRequest { objective: string; max_steps: number; max_retries: number; approval_required: boolean }
