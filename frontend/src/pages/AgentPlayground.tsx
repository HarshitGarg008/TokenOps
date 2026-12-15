import { useEffect, useState, useRef } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/hooks/useAuth";
import { agents, watchAgent } from "@/services/agents";
import type { AgentRun } from "@/types/agents";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { BrainCircuit, Plus, Send, Loader2, ShieldCheck, MessageSquare, Settings2, Copy, RefreshCw } from "lucide-react";
import { useSessionStorage } from "@/hooks/useSessionStorage";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

function Workspace({ org, user }: { org: string; user: string }) {
  const client = useQueryClient();
  const [thread, setThread] = useState<string>(() => crypto.randomUUID());
  const [objective, setObjective] = useState("");
  const [maxSteps, setMaxSteps] = useSessionStorage(`tokenops:agents:${org}:${user}:steps`, 7);
  const [maxRetries, setMaxRetries] = useSessionStorage(`tokenops:agents:${org}:${user}:retries`, 3);
  const [approval, setApproval] = useSessionStorage(`tokenops:agents:${org}:${user}:approval`, false);
  const [titles, setTitles] = useSessionStorage<Record<string, string>>(`tokenops:agents:${org}:${user}:titles`, {});
  const stream = useRef<AbortController | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [live, setLive] = useState<AgentRun | null>(null);
  const threadsKey = ["agent-threads", org, user];
  const runsKey = ["agent-runs", org, user, thread];
  const threads = useQuery({ queryKey: threadsKey, queryFn: () => agents.threads(org) });
  const runs = useQuery({ queryKey: runsKey, queryFn: () => agents.runs(org, thread), refetchInterval: busy ? 3000 : false });
  useEffect(() => {
    if (!busy) return;
    const controller = new AbortController();
    stream.current = controller;
    void (async () => {
      while (!controller.signal.aborted) {
        try { await watchAgent(org, thread, controller.signal, run => { if (!controller.signal.aborted) setLive(run); }); }
        catch { break; } // Polling remains available if SSE fails.
        break;
      }
    })();
    return () => controller.abort();
  }, [busy, org, thread]);
  const history = runs.data ?? [];
  const latest = live ?? history[0];
  const display = latest ? [latest, ...history.filter(r => r.run_id !== latest.run_id)] : history;
  const blocked = latest && ["running", "pending", "awaiting_approval"].includes(latest.status);
  function select(id: string) { setThread(id); setLive(null); setError(""); }
  async function perform(action: () => Promise<AgentRun>) {
    setBusy(true); setError(""); setLive(null);
    try { const result = await action(); stream.current?.abort(); setLive(result); }
    catch { stream.current?.abort(); setLive(null); setError("Request failed or disconnected. Refresh history before retrying; execution may have started."); }
    finally {
      await Promise.all([client.invalidateQueries({queryKey: threadsKey}), client.invalidateQueries({queryKey: runsKey})]);
      setBusy(false);
    }
  }
  const prompts = ["Analyze our AI expenditure", "Review monthly budget utilization", "Detect unusual usage spikes", "Recommend model routing optimizations"];
  return <div className="space-y-5 text-slate-100">
    <header className="flex items-center gap-3"><div className="rounded-xl bg-indigo-500/15 p-3"><BrainCircuit className="text-indigo-300" /></div><div><h1 className="text-2xl font-semibold">AI Agents</h1><p className="text-sm text-slate-400">Intelligent orchestration for your AI infrastructure</p></div></header>
    <div className="grid gap-4 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="rounded-xl border border-slate-800 bg-[#0d1320] p-4 space-y-4 self-start">
        <Button className="w-full bg-indigo-600 text-white hover:bg-indigo-500" disabled={busy} onClick={() => select(crypto.randomUUID())}><Plus className="size-4"/> New thread</Button>
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Conversations</p>
        {threads.isError && <p role="alert">Could not load threads.</p>}
        {threads.data?.map(t => <button key={t.thread_id} disabled={busy} title={titles[t.thread_id] || t.thread_id} className={`flex w-full items-center gap-2 rounded-lg p-3 text-left text-sm ${t.thread_id === thread ? "bg-indigo-500/15 text-indigo-300" : "hover:bg-slate-800"}`} onClick={() => select(t.thread_id)}><MessageSquare className="size-4 shrink-0"/><span className="truncate">{titles[t.thread_id] || (t.thread_id === thread && history.length ? history[history.length-1].objective : `Thread ${t.thread_id.slice(0,8)}`)}</span></button>)}
      </aside>
      <main className="min-w-0 space-y-4">
        {runs.isError && <p role="alert">Could not load execution history.</p>}
        {!display.length && !busy && !runs.isLoading && <section className="rounded-xl border border-slate-800 bg-[#0d1320] p-8 text-center"><BrainCircuit className="mx-auto mb-4 size-10 text-indigo-300"/><h2 className="text-xl font-semibold">How can TokenOps help?</h2><p className="mt-2 text-sm text-slate-400">Ask your agents to analyze costs, budgets, performance or knowledge.</p><div className="mt-6 grid gap-3 sm:grid-cols-2">{prompts.map(p => <button key={p} className="rounded-lg border border-slate-700 p-3 text-left text-sm hover:border-indigo-400" onClick={() => setObjective(p)}>{p}</button>)}</div></section>}
        {display.slice().reverse().map(run => <article key={run.run_id} className="space-y-4">
          <div className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-indigo-600 px-4 py-3 text-sm whitespace-pre-wrap break-words">{run.objective}</div>
          <section className="rounded-xl border border-slate-800 bg-[#0d1320] p-4 space-y-4">
            <div className="flex flex-wrap items-center gap-2"><BrainCircuit className="size-5 text-indigo-300"/><span className="font-medium">TokenOps</span><span className={`ml-auto rounded-full px-3 py-1 text-xs ${run.status === "completed" ? "bg-emerald-500/10 text-emerald-300" : "bg-indigo-500/15 text-indigo-300"}`}>{run.status.replaceAll("_", " ")}</span></div>
            <div className="h-1.5 overflow-hidden rounded-full bg-slate-800"><div className="h-full bg-indigo-500 transition-all" style={{width: `${Math.min(100, run.step_count / Math.max(1,run.max_steps)*100)}%`}}/></div>
            <p className="text-xs text-slate-400">{run.step_count}/{run.max_steps} step limit {run.next_nodes?.length ? ` · Next: ${run.next_nodes.join(", ")}` : ""}</p>
            <details className="rounded-lg border border-slate-800 p-3" open={run.status === "running" || undefined}><summary className="cursor-pointer text-sm font-medium">Execution activity · {run.execution_steps.length} agents</summary><div className="mt-3 space-y-3 border-l border-slate-700 pl-4">
              {run.routing_decisions.map((d,i) => <div key={i} className="text-sm"><p className="text-indigo-300">Supervisor → {d.next_agent.replaceAll("_", " ")} <span className="text-xs text-slate-400">({d.strategy})</span></p><p className="mt-1 text-xs leading-relaxed text-slate-400">{d.reason}</p></div>)}
              {run.execution_steps.map(step => <div key={step.step_number} className="flex flex-wrap justify-between gap-2 text-sm"><span>{step.agent_name.replaceAll("_", " ")}</span><span className={step.status === "completed" ? "text-emerald-300" : "text-amber-300"}>{step.status} · {Math.round(step.latency_ms)} ms</span></div>)}
              <div className="flex flex-wrap gap-2">{run.tools?.map(tool => <span key={tool.execution_id} className={`rounded-md px-2 py-1 text-xs ${tool.success ? "bg-emerald-500/10 text-emerald-300" : "bg-red-500/10 text-red-300"}`}>{tool.tool_name} · {tool.success ? "success" : "failed"}{tool.reused ? " · reused" : ""}</span>)}</div>
            </div></details>
            {run.final_response && <><div className="agent-markdown text-sm leading-7 break-words [&_h1]:text-xl [&_h2]:text-lg [&_h3]:font-semibold [&_p]:my-3 [&_ul]:list-disc [&_ol]:list-decimal [&_li]:ml-5 [&_pre]:overflow-auto [&_pre]:bg-slate-950 [&_pre]:p-3 [&_table]:block [&_table]:overflow-auto [&_td]:border [&_td]:p-2 [&_th]:border [&_th]:p-2"><ReactMarkdown remarkPlugins={[remarkGfm]} skipHtml>{run.final_response}</ReactMarkdown></div><Button variant="ghost" size="sm" onClick={() => void navigator.clipboard.writeText(run.final_response || "").catch(() => setError("Could not copy response."))}><Copy className="size-4"/> Copy answer</Button></>}
            {run.errors.map((e,i) => <p key={i} className="text-sm text-amber-300">{e.agent}: {e.message}</p>)}
            <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">{[["Tokens",run.metrics.total_tokens.toLocaleString()],["Known cost",`$${(run.metrics.total_cost_microusd/1e6).toFixed(6)}`],["Node time",`${(run.metrics.total_node_latency_ms/1000).toFixed(2)}s`],["Agents",String(run.execution_steps.length)]].map(([label,value]) => <div key={label} className="rounded-lg border border-slate-800 p-3"><p className="text-xs text-slate-400">{label}</p><p className="mt-1 font-semibold tabular-nums">{value}</p></div>)}</div>
            {run.metrics.unknown_cost_calls > 0 && <p className="text-xs text-amber-300">Cost incomplete: {run.metrics.unknown_cost_calls} unknown-cost calls.</p>}
            {run.run_id === latest?.run_id && run.requires_approval && run.status === "awaiting_approval" && <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 p-4 space-y-3"><h3 className="flex items-center gap-2 font-medium text-amber-300"><ShieldCheck className="size-5"/> Workflow approval required</h3><p className="text-sm text-slate-300">Approve this workflow to allow agent execution, or reject to cancel it.</p><div className="flex flex-wrap gap-2"><Button className="bg-emerald-600 text-white hover:bg-emerald-500" disabled={busy} onClick={() => void perform(() => agents.resume(org, thread, run.run_id, "approve"))}>Approve workflow</Button><Button variant="outline" disabled={busy} onClick={() => void perform(() => agents.resume(org, thread, run.run_id, "reject"))}>Reject</Button></div></div>}
          </section>
        </article>)}
        {busy && <div role="status" className="flex items-center gap-2 text-sm text-indigo-300"><Loader2 className="size-4 animate-spin"/> Processing workflow…</div>}
        <form className="space-y-3 rounded-xl border border-slate-700 bg-[#0d1320] p-4" onSubmit={e => { e.preventDefault(); if (busy || blocked || runs.isError || runs.isLoading || !objective.trim()) return; const body = {objective: objective.trim(), max_steps: maxSteps, max_retries: maxRetries, approval_required: approval}; setTitles(old => ({...old, [thread]: old[thread] || body.objective.slice(0,80)})); setObjective(""); void perform(() => agents.execute(org, thread, body)); }}>
          <textarea aria-label="Objective" placeholder="Ask TokenOps about your AI infrastructure…" className="min-h-24 w-full resize-y rounded-lg border border-slate-700 bg-transparent p-3 text-sm" value={objective} onChange={e => setObjective(e.target.value)} maxLength={10000} required />
          <details><summary className="cursor-pointer text-sm text-slate-400"><Settings2 className="mr-2 inline size-4"/> Execution settings · {maxSteps} steps · {maxRetries} retries{approval ? " · Approval required" : ""}</summary><div className="mt-3 flex flex-wrap items-end gap-3"><label className="text-sm">Max steps<Input type="number" min={1} max={50} value={maxSteps} onChange={e => setMaxSteps(Number(e.target.value))} required /></label><label className="text-sm">Retries<Input type="number" min={0} max={5} value={maxRetries} onChange={e => setMaxRetries(Number(e.target.value))} required /></label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={approval} onChange={e => setApproval(e.target.checked)} /> Require workflow approval</label></div></details>
          <div className="flex flex-wrap items-center justify-between gap-2"><Button variant="ghost" type="button" disabled={busy} onClick={() => { setLive(null); void runs.refetch(); }}><RefreshCw className="size-4"/> Refresh history</Button><Button className="bg-indigo-600 text-white hover:bg-indigo-500" type="submit" disabled={busy || !!blocked || runs.isLoading || runs.isError || !objective.trim() || !Number.isInteger(maxSteps) || maxSteps < 1 || maxSteps > 50 || !Number.isInteger(maxRetries) || maxRetries < 0 || maxRetries > 5}>{busy ? <Loader2 className="size-4 animate-spin"/> : <Send className="size-4"/>}{busy ? "Executing…" : "Run agent"}</Button></div>
          {error && <p role="alert" className="text-sm text-amber-300">{error}</p>}
        </form>
      </main>
    </div>
  </div>;
}

export default function AgentPlayground() {
  const { organization, user } = useAuth();
  if (!organization || !user) return <p>Select an organization.</p>;
  if (!["owner", "admin"].includes(organization.role)) return <p>Agent access requires an owner or administrator.</p>;
  return <Workspace key={`${organization.id}:${user.id}`} org={organization.id} user={user.id} />;
}
