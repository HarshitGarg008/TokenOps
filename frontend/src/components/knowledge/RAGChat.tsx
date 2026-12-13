import {
  useEffect,
  useRef,
  useState,
} from "react";

import type { FormEvent } from "react";

import {
  Bot,
  BrainCircuit,
  Send,
  Loader2,
  Trash2,
  Settings2,
  Database,
  Search,
  Info,
  RotateCcw,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";

import { useQueryClient } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";

import {
  useQueryKnowledge,
  useKnowledgeAccess,
} from "@/hooks/useKnowledge";

import RAGMessage from "./RAGMessage";

import type { RAGChatMessage } from "./RAGMessage";

import { useSessionStorage } from "@/hooks/useSessionStorage";

import RAGSessionStats from "./RAGSessionStats";

const MAX_QUESTION_LENGTH = 2000;

const MODELS = [
  {
    id: "default",
    label: "Default Model",
    description: "Use the configured RAG generation model.",
  },
  {
    id: "fast-model",
    label: "Fast Model",
    description: "Optimized for speed and cost.",
  },
  {
    id: "smart-model",
    label: "Smart Model",
    description: "Designed for complex questions.",
  },
  {
    id: "gemini-model",
    label: "Gemini Model",
    description: "Suitable for long-context generation.",
  },
];

const EXAMPLE_QUESTIONS = [
  "Summarize the key points in our documents.",
  "What policies are mentioned in the knowledge base?",
  "What are the important guidelines I should know?",
];

function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    return "An unexpected error occurred. Please try again.";
  }

  const status = error.response?.status;

  const detail = error.response?.data?.detail;

  if (typeof detail === "string") {
    return detail;
  }

  switch (status) {
    case 401:
      return "Your session has expired. Please log in again.";

    case 402:
      return "Your organization has exceeded its AI budget.";

    case 403:
      return "You do not have permission to query this knowledge base.";

    case 404:
      return "The requested knowledge resource was not found.";

    case 422:
      return "Invalid question or retrieval configuration.";

    case 429:
      return "Too many requests. Please try again shortly.";

    case 502:
      return "The AI provider is currently unavailable.";

    case 503:
      return "The knowledge service is temporarily unavailable.";

    default:
      if (error.code === "ECONNABORTED") {
        return "The request timed out. Please try again.";
      }

      return "Unable to query the knowledge base. Please try again.";
  }
}

export default function RAGChat() {
  const { organizationId, isAdmin } = useKnowledgeAccess();

  const queryClient = useQueryClient();

  const queryMutation = useQueryKnowledge();

  // ==========================================
  // CHAT STATE
  // ==========================================

  const [messages, setMessages] = useState<
    RAGChatMessage[]
  >([]);

  const [question, setQuestion] = useState("");

  // ==========================================
  // RAG CONFIGURATION
  // ==========================================

const storagePrefix =
  `tokenops:knowledge-assistant:${organizationId}`;

const [model, setModel] = useSessionStorage(
  `${storagePrefix}:model`,
  "default"
);

const [topK, setTopK] = useSessionStorage(
  `${storagePrefix}:topK`,
  5
);

  const bottomRef = useRef<HTMLDivElement>(null);

  const submittingRef = useRef(false);

  const isLoading = queryMutation.isPending;

  // ==========================================
  // AUTO SCROLL
  // ==========================================

  useEffect(() => {
    bottomRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, isLoading]);

  // ==========================================
  // SUBMIT RAG QUESTION
  // ==========================================

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    const trimmedQuestion = question.trim();

    if (
      !isAdmin ||
      isLoading ||
      submittingRef.current ||
      !trimmedQuestion
    ) {
      return;
    }

    if (
      trimmedQuestion.length > MAX_QUESTION_LENGTH
    ) {
      toast.error(
        `Questions cannot exceed ${MAX_QUESTION_LENGTH} characters.`
      );

      return;
    }

    submittingRef.current = true;

    const userMessage: RAGChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: trimmedQuestion,
      timestamp: new Date().toISOString(),
    };

    setMessages((previous) => [
      ...previous,
      userMessage,
    ]);

    setQuestion("");

    try {
      const response =
        await queryMutation.mutateAsync({
          question: trimmedQuestion,
          model:
            model === "default"
              ? null
              : model,
          top_k: topK,
        });

      const assistantMessage: RAGChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: response.answer,
        timestamp: new Date().toISOString(),
        response,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);
    } catch (error) {
      const errorMessage = getErrorMessage(error);

      const assistantMessage: RAGChatMessage = {
        id: crypto.randomUUID(),
        role: "assistant",
        content: errorMessage,
        timestamp: new Date().toISOString(),
        isError: true,
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

      toast.error("Knowledge query failed", {
        description: errorMessage,
      });
    } finally {
      submittingRef.current = false;

      // Refresh cost and usage dashboards.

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

  // ==========================================
  // CLEAR CONVERSATION
  // ==========================================

  function clearConversation() {
    if (isLoading || submittingRef.current) {
      return;
    }

    setMessages([]);

    setQuestion("");

    queryMutation.reset();

    toast.success("Conversation cleared");
  }

  // ==========================================
// RESET CONFIGURATION
// ==========================================

function resetConfiguration() {
  if (isLoading || submittingRef.current) {
    return;
  }

  setModel("default");
  setTopK(5);

  toast.success("Configuration reset to defaults");
}

  // ==========================================
  // ACCESS CONTROL
  // ==========================================

  if (!isAdmin) {
    return (
      <div className="rounded-xl border border-slate-800 bg-[#111827] p-8 text-center">
        <Database className="mx-auto mb-4 h-10 w-10 text-slate-500" />

        <h2 className="text-lg font-semibold">
          Administrator access required
        </h2>

        <p className="mt-2 text-sm text-slate-400">
          Only organization owners and administrators
          can query the knowledge base.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* ======================================
          PAGE HEADER
          ====================================== */}

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="flex items-center gap-3 text-3xl font-bold">
            <BrainCircuit className="h-8 w-8 text-indigo-400" />

            Knowledge Assistant
          </h1>

          <p className="mt-2 text-slate-400">
            Ask questions and get AI-generated answers
            grounded in your organization's documents.
          </p>
        </div>

        <Button
          variant="outline"
          disabled={
            isLoading || messages.length === 0
          }
          onClick={clearConversation}
        >
          <Trash2 className="mr-2 h-4 w-4" />

          Clear Chat
        </Button>
      </div>

      {/* ======================================
    SESSION ANALYTICS
    ====================================== */}

<RAGSessionStats messages={messages} />

      {/* ======================================
          MAIN LAYOUT
          ====================================== */}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-[280px_minmax(0,1fr)]">
        {/* Configuration Panel */}

        <aside className="h-fit space-y-6 rounded-xl border border-slate-800 bg-[#111827] p-5">
          <div className="flex items-center gap-2">
            <Settings2 className="h-5 w-5 text-indigo-400" />

            <h2 className="font-semibold">
              RAG Configuration
            </h2>
          </div>

          {/* Generation Model */}

          <div className="space-y-2">
            <Label htmlFor="rag-model">
              Generation Model
            </Label>

            <select
              id="rag-model"
              value={model}
              disabled={isLoading}
              onChange={(event) =>
                setModel(event.target.value)
              }
              className="w-full rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm"
            >
              {MODELS.map((item) => (
                <option
                  key={item.id}
                  value={item.id}
                >
                  {item.label}
                </option>
              ))}
            </select>

            <p className="text-xs text-slate-500">
              {
                MODELS.find(
                  (item) => item.id === model
                )?.description
              }
            </p>
          </div>

          {/* Top K */}

          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <Label htmlFor="rag-top-k">
                Retrieved Chunks (Top K)
              </Label>

              <span className="font-medium text-indigo-400">
                {topK}
              </span>
            </div>

            <input
              id="rag-top-k"
              type="range"
              min={1}
              max={10}
              step={1}
              value={topK}
              disabled={isLoading}
              onChange={(event) =>
                setTopK(Number(event.target.value))
              }
              className="w-full accent-indigo-500"
            />

            <div className="flex justify-between text-xs text-slate-500">
              <span>Focused</span>

              <span>More Context</span>
            </div>

            <p className="text-xs leading-relaxed text-slate-500">
              Controls the maximum number of relevant
              document chunks retrieved for each question.
            </p>
          </div>

          {/* Reset Configuration */}

<div className="border-t border-slate-800 pt-4">
  <Button
    type="button"
    variant="outline"
    size="sm"
    disabled={isLoading}
    onClick={resetConfiguration}
    className="w-full"
  >
    <RotateCcw className="mr-2 size-4" />
    Reset Configuration
  </Button>
</div>

          {/* Retrieval Engine */}

          <div className="space-y-3 rounded-lg border border-slate-800 bg-[#090d16] p-3">
            <p className="text-sm font-medium">
              Retrieval Engine
            </p>

            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Database className="h-4 w-4 text-indigo-400" />

              Semantic Vector Search
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-400">
              <Search className="h-4 w-4 text-indigo-400" />

              Keyword Search
            </div>

            <div className="flex items-center gap-2 text-xs text-slate-400">
              <BrainCircuit className="h-4 w-4 text-indigo-400" />

              Reciprocal Rank Fusion
            </div>
          </div>

          {/* Context Information */}

          <div className="flex items-start gap-2 rounded-lg border border-indigo-500/20 bg-indigo-500/5 p-3">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-indigo-400" />

            <p className="text-xs leading-relaxed text-slate-400">
              Each question is answered independently
              using your organization's indexed documents.
              Previous chat messages are not included
              in retrieval.
            </p>
          </div>
        </aside>

        {/* ====================================
            CHAT PANEL
            ==================================== */}

        <section className="flex min-w-0 flex-col overflow-hidden rounded-xl border border-slate-800 bg-[#111827]">
          {/* Chat Header */}

          <div className="flex items-center gap-3 border-b border-slate-800 p-4">
            <div className="rounded-lg bg-indigo-500/15 p-2">
              <Bot className="h-6 w-6 text-indigo-400" />
            </div>

            <div>
              <h2 className="font-semibold">
                TokenOps Knowledge Assistant
              </h2>

              <p className="text-xs text-slate-400">
                Powered by Hybrid RAG
              </p>
            </div>
          </div>

          {/* Messages */}

          <div
            className="h-[540px] space-y-6 overflow-y-auto p-5"
            role="log"
            aria-label="Knowledge assistant conversation"
            aria-live="polite"
          >
            {/* Empty State */}

            {messages.length === 0 && !isLoading && (
              <div className="flex h-full flex-col items-center justify-center gap-4 text-center">
                <BrainCircuit className="h-16 w-16 text-indigo-400" />

                <h2 className="text-xl font-semibold">
                  Explore your knowledge base
                </h2>

                <p className="max-w-md text-sm text-slate-400">
                  Ask questions about your indexed
                  documents and receive answers with
                  relevant source references.
                </p>

                <div className="flex max-w-md flex-col gap-2">
                  {EXAMPLE_QUESTIONS.map(
                    (example) => (
                      <button
                        key={example}
                        type="button"
                        onClick={() =>
                          setQuestion(example)
                        }
                        className="rounded-lg border border-slate-700 px-4 py-3 text-left text-xs text-slate-300 transition-colors hover:bg-slate-800"
                      >
                        {example}
                      </button>
                    )
                  )}
                </div>
              </div>
            )}

            {/* Chat History */}

            {messages.map((message) => (
              <RAGMessage
                key={message.id}
                message={message}
              />
            ))}

            {/* Loading State */}

            {isLoading && (
              <div className="flex items-start gap-3">
                <div className="rounded-lg bg-indigo-500/15 p-2">
                  <Bot className="h-5 w-5 text-indigo-400" />
                </div>

                <div className="flex items-center gap-3 rounded-xl border border-slate-800 bg-[#0d1320] p-4">
                  <Loader2 className="h-5 w-5 animate-spin text-indigo-400" />

                  <div>
                    <p className="text-sm font-medium">
                      Searching your knowledge base...
                    </p>

                    <p className="mt-1 text-xs text-slate-500">
                      Retrieving context and generating
                      an answer.
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div ref={bottomRef} />
          </div>

          {/* Question Input */}

          <form
            onSubmit={handleSubmit}
            className="space-y-2 border-t border-slate-800 p-4"
          >
            <div className="flex items-end gap-3">
              <textarea
                aria-label="Knowledge base question"
                value={question}
                disabled={isLoading}
                maxLength={MAX_QUESTION_LENGTH}
                onChange={(event) =>
                  setQuestion(event.target.value)
                }
                placeholder="Ask a question about your documents..."
                rows={2}
                className="min-w-0 flex-1 resize-none rounded-lg border border-slate-700 bg-[#090d16] p-3 text-sm outline-none focus:border-indigo-500"
                onKeyDown={(event) => {
                  if (
                    event.key === "Enter" &&
                    !event.shiftKey &&
                    !event.nativeEvent.isComposing
                  ) {
                    event.preventDefault();

                    event.currentTarget.form?.requestSubmit();
                  }
                }}
              />

              <Button
                type="submit"
                disabled={
                  isLoading || !question.trim()
                }
                className="bg-indigo-600 text-white hover:bg-indigo-500"
              >
                {isLoading ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}

                Send
              </Button>
            </div>

            <div className="flex justify-between gap-3 text-xs text-slate-500">
              <span>
                Enter to send · Shift + Enter for a new line
              </span>

              <span>
                {question.length}/{MAX_QUESTION_LENGTH}
              </span>
            </div>
          </form>
        </section>
      </div>
    </div>
  );
}