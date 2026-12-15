import api from "@/services/api";
import type { AgentRequest, AgentRun } from "@/types/agents";

const base = (org: string) => `/organizations/${org}/agents/threads`;
export const agents = {
  async threads(org: string) { return (await api.get<{thread_id: string}[]>(base(org))).data; },
  async runs(org: string, thread: string) { return (await api.get<AgentRun[]>(`${base(org)}/${thread}/runs`)).data; },
  async execute(org: string, thread: string, body: AgentRequest) { return (await api.post<AgentRun>(`${base(org)}/${thread}/execute`, body, { timeout: 0 })).data; },
  async resume(org: string, thread: string, run_id: string, decision: "approve" | "reject") { return (await api.post<AgentRun>(`${base(org)}/${thread}/resume`, { run_id, decision }, { timeout: 0 })).data; },
};

export async function watchAgent(org: string, thread: string, signal: AbortSignal, onRun: (run: AgentRun) => void) {
  const response = await fetch(`/api/v1${base(org)}/${thread}/events`, { signal, headers: { Authorization: `Bearer ${sessionStorage.getItem("access_token")}` } });
  if (!response.ok || !response.body) throw new Error("Live stream unavailable");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = "";
  try {
    while (!signal.aborted) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += value;
      let end: number;
      while ((end = buffer.indexOf("\n\n")) >= 0) {
        const frame = buffer.slice(0, end);
        buffer = buffer.slice(end + 2);
        if (frame.startsWith("data: ")) {
          const run = JSON.parse(frame.slice(6)) as AgentRun | null;
          if (run) onRun(run);
        }
      }
    }
  } finally { await reader.cancel().catch(() => undefined); reader.releaseLock(); }
}
