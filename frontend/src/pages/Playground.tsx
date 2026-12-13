import {
  useState,
  useRef,
  useEffect,
  type FormEvent,
} from "react";

import {
  Bot,
  User,
  Send,
  Loader2,
  Trash2,
  KeyRound,
  Eye,
  EyeOff,
  Settings2,
  DollarSign,
  Layers,
  Clock,
  ArrowRight,
  Square,
  RotateCcw,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";
import { useQueryClient } from "@tanstack/react-query";

import { useAuth } from "@/hooks/useAuth";
import { gatewayService } from "@/services/gateway";

import type {
  PlaygroundMessage,
  ChatResponse,
} from "@/types/gateway";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

import { useSessionStorage } from "@/hooks/useSessionStorage";

const MODELS = [
  {
    id: "auto",
    label: "Auto — Intelligent Routing",
    description:
      "Automatically selects a model based on request complexity",
  },
  {
    id: "fast-model",
    label: "Fast Model",
    description:
      "Low latency and lightweight tasks",
  },
  {
    id: "smart-model",
    label: "Smart Model",
    description:
      "Complex reasoning and detailed responses",
  },
  {
    id: "gemini-model",
    label: "Gemini Model",
    description:
      "Google Gemini inference",
  },
];

function formatCost(cost: number | null) {
  return cost === null
    ? "Unknown"
    : `$${cost.toFixed(8)}`;
}

function ResponseMetrics({
  metrics,
}: {
  metrics: ChatResponse;
}) {
  return (
    <div className="mt-4 space-y-3 border-t border-slate-800 pt-4">

      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-400">

  <span>{metrics.requested_model}</span>

  {metrics.selected_model &&
    metrics.selected_model !== metrics.requested_model && (
      <>
        <ArrowRight className="size-3" />

        <span className="font-medium text-indigo-400">
          {metrics.selected_model}
        </span>
      </>
    )}

  <ArrowRight className="size-3" />

  <span className="text-indigo-300">
    {metrics.actual_model}
  </span>

  {metrics.requested_model === "auto" && (
    <span className="rounded-full bg-violet-500/10 px-3 py-1 text-xs font-medium text-violet-400">
      Auto Routed
    </span>
  )}

  {metrics.cache_hit && (
    <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-400">
      Redis Cache Hit
    </span>
  )}

</div>

{metrics.requested_model === "auto" &&
  metrics.routing_reason && (
    <p className="text-xs text-slate-500">
      Routing reason:{" "}
      {metrics.routing_reason.replaceAll("_", " ")}
    </p>
  )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">

        <div className="rounded-lg bg-[#090d16] p-3">
          <p className="text-xs text-slate-500">
            Input tokens
          </p>

          <p className="mt-1 font-semibold">
            {metrics.usage.prompt_tokens.toLocaleString()}
          </p>
        </div>

        <div className="rounded-lg bg-[#090d16] p-3">
          <p className="text-xs text-slate-500">
            Output tokens
          </p>

          <p className="mt-1 font-semibold">
            {metrics.usage.completion_tokens.toLocaleString()}
          </p>
        </div>

        <div className="rounded-lg bg-[#090d16] p-3">
          <p className="text-xs text-slate-500">
            Latency
          </p>

          <p className="mt-1 font-semibold">
            {metrics.latency_ms.toFixed(0)} ms
          </p>
        </div>

        <div className="rounded-lg bg-[#090d16] p-3">
          <p className="text-xs text-slate-500">
            Estimated cost
          </p>

          <p className="mt-1 break-all font-semibold text-emerald-400">
            {formatCost(metrics.estimated_cost_usd)}
          </p>
        </div>

      </div>

      <p className="break-all font-mono text-[10px] text-slate-500">
        Request ID: {metrics.request_id}
      </p>

    </div>
  );
}

function PlaygroundWorkspace() {
  const { organization } = useAuth();

  const storagePrefix =
    `tokenops:playground:${organization?.id}`;

  // API key remains in memory only.
  const [apiKey, setApiKey] = useState("");
  const [showKey, setShowKey] = useState(false);

  // Persistent configuration.
  const [model, setModel] = useSessionStorage(
    `${storagePrefix}:model`,
    "auto"
  );

  const [temperature, setTemperature] =
    useSessionStorage(
      `${storagePrefix}:temperature`,
      0.7
    );

  const [maxTokens, setMaxTokens] =
    useSessionStorage(
      `${storagePrefix}:maxTokens`,
      512
    );

  const [systemPrompt, setSystemPrompt] =
    useSessionStorage(
      `${storagePrefix}:systemPrompt`,
      "You are a helpful AI assistant."
    );

  // Conversation state.
  const [messages, setMessages] =
    useState<PlaygroundMessage[]>([]);

  const [prompt, setPrompt] = useState("");
  const [loading, setLoading] = useState(false);

  const queryClient = useQueryClient();

  const bottomRef = useRef<HTMLDivElement>(null);

  const controllerRef = useRef<AbortController | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
    });
  }, [messages, loading]);

  useEffect(() => {
    return () => {
      controllerRef.current?.abort();
    };
  }, []);

  const responses = messages.flatMap((message) =>
    message.metrics ? [message.metrics] : []
  );

  const totalTokens = responses.reduce(
    (sum, response) => sum + response.usage.total_tokens,
    0
  );

  const totalCost = responses.reduce(
    (sum, response) =>
      sum + (response.estimated_cost_usd ?? 0),
    0
  );

  const unknownCosts = responses.filter(
    (response) => response.estimated_cost_usd === null
  ).length;

  const averageLatency = responses.length
    ? responses.reduce(
        (sum, response) => sum + response.latency_ms,
        0
      ) / responses.length
    : 0;

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    const content = prompt.trim();

    if (!content || loading || controllerRef.current) return;

    if (!apiKey.trim().startsWith("tkops_")) {
      toast.error("Enter a valid TokenOps API key");
      return;
    }

    const userMessage: PlaygroundMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content,
    };

    const conversation = [...messages, userMessage];

    const controller = new AbortController();

    controllerRef.current = controller;

    setMessages(conversation);
    setPrompt("");
    setLoading(true);

    try {
      const response = await gatewayService.chat(
        {
          model,
          temperature,
          max_tokens: maxTokens,

          messages: [
            ...(systemPrompt.trim()
              ? [
                  {
                    role: "system" as const,
                    content: systemPrompt.trim(),
                  },
                ]
              : []),

            ...conversation.map(({ role, content }) => ({
              role,
              content,
            })),
          ],
        },

        apiKey.trim(),
        controller.signal
      );

      const assistantMessage: PlaygroundMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.content,
        metrics: response,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

    } catch (error) {
      // Remove the unsuccessful message and restore the draft.
      setMessages(messages);
      setPrompt(content);

      if (axios.isCancel(error)) {
        toast.info("Stopped waiting for response");

      } else if (axios.isAxiosError(error)) {
        const status = error.response?.status;
        const detail = error.response?.data?.detail;

        if (status === 401) {
          toast.error("API key is invalid or revoked");

        }else if (status === 402) {

  toast.error(
    typeof detail === "string"
      ? detail
      : "Organization monthly AI budget exhausted"
  );

} else if (status === 429) {
          const retryAfter = Number(
    error.response?.headers["retry-after"]
  );

  toast.error(
    Number.isFinite(retryAfter) && retryAfter > 0
      ? `Rate limit exceeded. Try again in ${retryAfter} seconds.`
      : "Rate limit exceeded. Try again later."
  );

} else if (status === 503) {

  toast.error(
    "Gateway temporarily unavailable. Please try again shortly."
  );

        } else if (status === 502 || status === 504) {
          toast.error("LLM provider unavailable or timed out");

        } else {
          toast.error(
            typeof detail === "string"
              ? detail
              : "Gateway request failed"
          );
        }

      } else {
        toast.error("Unexpected gateway error");
      }

    } finally {
      controllerRef.current = null;
      setLoading(false);

      // Failed requests can also produce usage records.
      void queryClient.invalidateQueries({
        queryKey: ["analytics"],
      });

      void queryClient.invalidateQueries({
        queryKey: ["usage"],
      });

      void queryClient.invalidateQueries({
  queryKey: ["budget"],
});
    }
  }

  function clearConversation() {
    if (loading) return;

    setMessages([]);
    setPrompt("");

    toast.success("Conversation cleared");
  }
  function resetConfiguration() {
  if (loading) return;

  setModel("auto");
  setTemperature(0.7);
  setMaxTokens(512);
  setSystemPrompt(
    "You are a helpful AI assistant."
  );

  toast.success("Configuration reset to defaults");
}

  return (
    <div className="space-y-6">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">
            LLM Playground
          </h1>

          <p className="mt-2 text-slate-400">
            Experiment with models and monitor inference costs.
          </p>
        </div>

        <Button
          variant="outline"
          disabled={loading || messages.length === 0}
          onClick={clearConversation}
        >
          <Trash2 className="size-4" />
          Clear Chat
        </Button>

      </div>

      {/* Session statistics */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">

        <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">

          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Conversation Tokens
            </p>

            <Layers className="size-5 text-indigo-400" />
          </div>

          <p className="mt-3 text-2xl font-bold">
            {totalTokens.toLocaleString()}
          </p>

        </div>

        <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">

          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Known Conversation Cost
            </p>

            <DollarSign className="size-5 text-emerald-400" />
          </div>

          <p className="mt-3 text-2xl font-bold">
            ${totalCost.toFixed(8)}
          </p>

          {unknownCosts > 0 && (
            <p className="mt-2 text-xs text-amber-400">
              Excludes {unknownCosts} unpriced responses
            </p>
          )}

        </div>

        <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">

          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Average Latency
            </p>

            <Clock className="size-5 text-sky-400" />
          </div>

          <p className="mt-3 text-2xl font-bold">
            {averageLatency.toFixed(0)} ms
          </p>

        </div>

      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[300px_minmax(0,1fr)]">

        {/* Configuration panel */}

        <aside className="h-fit space-y-6 rounded-xl border border-slate-800 bg-[#111827] p-5">

          <div className="flex items-center gap-2">

            <Settings2 className="size-5 text-indigo-400" />

            <h2 className="font-semibold">
              Configuration
            </h2>

          </div>

          {/* API key */}

          <div className="space-y-2">

            <Label htmlFor="gateway-key">
              Gateway API Key
            </Label>

            <div className="flex gap-2">

              <Input
                id="gateway-key"
                type={showKey ? "text" : "password"}
                value={apiKey}
                disabled={loading}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder="tkops_..."
                autoComplete="off"
                spellCheck={false}
              />

              <Button
                variant="outline"
                size="icon"
                aria-label={
                  showKey ? "Hide API key" : "Show API key"
                }
                onClick={() => setShowKey(!showKey)}
              >
                {showKey
                  ? <EyeOff className="size-4" />
                  : <Eye className="size-4" />}
              </Button>

            </div>

            <p className="flex items-start gap-2 text-xs text-slate-500">

              <KeyRound className="size-3 shrink-0" />

              Use a key belonging to your current workspace.
              It is not saved by this page.

            </p>

          </div>

          {/* Model selection */}

          <div className="space-y-2">

            <Label htmlFor="model">Model</Label>

            <select
              id="model"
              value={model}
              disabled={loading}
              onChange={(e) => setModel(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            >

              {MODELS.map((item) => (
                <option key={item.id} value={item.id}>
                  {item.label}
                </option>
              ))}

            </select>

            <p className="text-xs text-slate-500">
              {MODELS.find((item) => item.id === model)?.description}
            </p>

          </div>

          {/* Temperature */}

          <div className="space-y-3">

            <div className="flex justify-between">

              <Label htmlFor="temperature">
                Temperature
              </Label>

              <span className="text-sm text-indigo-400">
                {temperature.toFixed(1)}
              </span>

            </div>

            <input
              id="temperature"
              type="range"
              min={0}
              max={2}
              step={0.1}
              value={temperature}
              disabled={loading}
              onChange={(e) =>
                setTemperature(Number(e.target.value))
              }
              className="w-full accent-indigo-500"
            />

            <div className="flex justify-between text-xs text-slate-500">
              <span>Precise</span>
              <span>Creative</span>
              <div
  className={`rounded-lg border p-3 text-xs ${
    temperature === 0
      ? "border-emerald-500/20 bg-emerald-500/10 text-emerald-400"
      : "border-amber-500/20 bg-amber-500/10 text-amber-400"
  }`}
>
  <p className="font-medium">
    {temperature === 0
      ? "Redis Cache Eligible"
      : "Redis Cache Bypassed"}
  </p>

  <p className="mt-1 opacity-80">
    {temperature === 0
      ? "Identical requests may be served from Redis when caching is enabled."
      : "Set temperature to 0 to make requests eligible for response caching."}
  </p>
</div>
            </div>

          </div>

          {/* Maximum output tokens */}

          <div className="space-y-2">

            <Label htmlFor="max-tokens">
              Max Output Tokens
            </Label>

            <select
              id="max-tokens"
              value={maxTokens}
              disabled={loading}
              onChange={(e) =>
                setMaxTokens(Number(e.target.value))
              }
              className="w-full rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            >

              {[128, 256, 512, 1024, 2048, 4096].map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}

            </select>

          </div>

          {/* System prompt */}

          <div className="space-y-2">

            <Label htmlFor="system-prompt">
              System Prompt
            </Label>

            <textarea
              id="system-prompt"
              value={systemPrompt}
              disabled={loading}
              onChange={(e) =>
                setSystemPrompt(e.target.value)
              }
              rows={5}
              className="w-full resize-y rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            />

          </div>

          <div className="border-t border-slate-800 pt-4">
  <Button
    type="button"
    variant="outline"
    size="sm"
    disabled={loading}
    onClick={resetConfiguration}
    className="w-full"
  >
    <RotateCcw className="mr-2 size-4" />
    Reset Configuration
  </Button>
</div>

        </aside>

        {/* Chat panel */}

        <section className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-slate-800 bg-[#111827]">

          <div className="flex items-center gap-3 border-b border-slate-800 p-4">

            <div className="rounded-lg bg-indigo-500/15 p-2">
              <Bot className="size-6 text-indigo-400" />
            </div>

            <div>

              <h2 className="font-semibold">
                TokenOps Assistant
              </h2>

              <p className="text-xs text-slate-400">
                Powered by TokenOps Gateway
              </p>

            </div>

          </div>

          <div className="h-[520px] space-y-6 overflow-y-auto p-5">

            {messages.length === 0 && !loading && (
              <div className="flex h-full flex-col items-center justify-center gap-4 text-center">

                <Bot className="size-16 text-indigo-400" />

                <h2 className="text-xl font-semibold">
                  Start a conversation
                </h2>

                <p className="max-w-sm text-sm text-slate-400">
                  Enter your API key, select a model and send
                  your first message.
                </p>

                <div className="flex flex-wrap justify-center gap-2">

                  {[
                    "Explain the CAP theorem",
                    "How does Redis caching work?",
                    "Explain vector databases",
                  ].map((example) => (

                    <button
                      key={example}
                      type="button"
                      onClick={() => setPrompt(example)}
                      className="rounded-lg border border-slate-700 px-3 py-2 text-xs text-slate-300 hover:bg-slate-800"
                    >
                      {example}
                    </button>

                  ))}

                </div>

              </div>
            )}

            {messages.map((message) => (

              <div
                key={message.id}
                className={`flex items-start gap-3 ${
                  message.role === "user"
                    ? "flex-row-reverse"
                    : ""
                }`}
              >

                <div className="shrink-0 rounded-lg bg-indigo-500/15 p-2">

                  {message.role === "user"
                    ? <User className="size-5 text-indigo-300" />
                    : <Bot className="size-5 text-indigo-300" />}

                </div>

                <div className={`min-w-0 max-w-[90%] rounded-xl p-4 ${
                  message.role === "user"
                    ? "bg-indigo-600"
                    : "border border-slate-800 bg-[#0d1320]"
                }`}>

                  <p className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                    {message.content}
                  </p>

                  {message.metrics && (
                    <ResponseMetrics metrics={message.metrics} />
                  )}

                </div>

              </div>

            ))}

            {loading && (
              <div className="flex items-center gap-3 text-sm text-slate-400">

                <Loader2 className="size-5 animate-spin text-indigo-400" />

                Generating response...

              </div>
            )}

            <div ref={bottomRef} />

          </div>

          {/* Message input */}

          <form
            onSubmit={handleSubmit}
            className="flex items-end gap-3 border-t border-slate-800 p-4"
          >

            <textarea
              aria-label="Message"
              value={prompt}
              disabled={loading}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="Enter your message..."
              rows={2}
              className="min-w-0 flex-1 resize-none rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm outline-none focus:border-indigo-500"
              onKeyDown={(e) => {
                if (
                  e.key === "Enter" &&
                  !e.shiftKey &&
                  !e.nativeEvent.isComposing
                ) {
                  e.preventDefault();
                  e.currentTarget.form?.requestSubmit();
                }
              }}
            />

            {loading ? (

              <Button
                type="button"
                variant="outline"
                onClick={() => controllerRef.current?.abort()}
                aria-label="Stop waiting for response"
              >
                <Square className="size-4" />
                Stop
              </Button>

            ) : (

              <Button
                type="submit"
                disabled={!prompt.trim() || !apiKey.trim()}
                className="bg-indigo-600 text-white hover:bg-indigo-500"
              >
                <Send className="size-4" />
                Send
              </Button>

            )}

          </form>

          <p className="px-4 pb-3 text-xs text-slate-500">
            Enter to send · Shift + Enter for a new line
          </p>

        </section>

      </div>

    </div>
  );
}

export default function Playground() {
  const { organization } = useAuth();

  if (!organization) {
    return (
      <p className="text-slate-400">
        Select an organization to access the playground.
      </p>
    );
  }

  return <PlaygroundWorkspace key={organization.id} />;
}