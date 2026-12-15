import { useState } from "react";

import {
  Activity,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Clock,
  DollarSign,
  FlaskConical,
  Loader2,
  Play,
  XCircle,
} from "lucide-react";

import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

import { Badge } from "@/components/ui/badge";

import {
  useEvaluationAccess,
  useEvaluationHistory,
  useEvaluationRun,
  useRunEvaluation,
} from "@/hooks/useEvaluations";

import type {
  EvaluationModel,
  EvaluationResult,
  EvaluationType,
} from "@/types/evaluation";

const CATEGORY_LABELS: Record<EvaluationType, string> = {
  llm: "LLM Quality",
  rag: "RAG Evaluation",
  agent: "Agent Orchestration",
  guardrail: "Guardrail Safety",
};

const PAGE_SIZE = 10;

function formatScore(score: number) {
  return `${(score * 100).toFixed(1)}%`;
}

function formatLatency(ms: number) {
  return ms >= 1000
    ? `${(ms / 1000).toFixed(2)} s`
    : `${ms.toFixed(1)} ms`;
}

function formatCost(cost: number | null) {
  return cost === null
    ? "Unknown"
    : `$${cost.toFixed(6)}`;
}

function formatMetricName(name: string) {
  return name
    .replaceAll("_", " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());
}

function ResultRow({
  result,
}: {
  result: EvaluationResult;
}) {
  return (
    <details className="rounded-lg border p-4">
      <summary className="flex cursor-pointer items-center gap-3">
        {result.status === "passed" ? (
          <CheckCircle2 className="h-5 w-5 text-green-500" />
        ) : (
          <XCircle className="h-5 w-5 text-red-500" />
        )}

        <div className="min-w-0 flex-1">
          <p className="font-medium">
            {result.name}
          </p>

          <p className="text-xs text-muted-foreground">
            {result.case_id}
          </p>
        </div>

        <Badge
          variant={
            result.status === "passed"
              ? "secondary"
              : "destructive"
          }
        >
          {result.status}
        </Badge>

        <span className="text-xs text-muted-foreground">
          {formatLatency(result.latency_ms)}
        </span>
      </summary>

      <div className="mt-4 space-y-4 border-t pt-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <div>
            <p className="text-xs text-muted-foreground">
              Tokens
            </p>

            <p className="font-medium">
              {result.total_tokens.toLocaleString()}
            </p>
          </div>

          <div>
            <p className="text-xs text-muted-foreground">
              Cost
            </p>

            <p className="font-medium">
              {formatCost(result.cost_usd)}
            </p>
          </div>

          <div>
            <p className="text-xs text-muted-foreground">
              Model
            </p>

            <p className="break-all text-sm font-medium">
              {result.actual_model ?? "Not applicable"}
            </p>
          </div>
        </div>

        {result.cache_hit && (
          <Badge variant="outline">
            Redis Cache Hit
          </Badge>
        )}

        {Object.entries(result.scores).map(
          ([name, score]) => (
            <div key={name} className="space-y-2">
              <div className="flex justify-between text-sm">
                <span>
                  {formatMetricName(name)}
                </span>

                <span>
                  {formatScore(score)}
                </span>
              </div>

              <div className="h-2 overflow-hidden rounded-full bg-muted">
                <div
                  className={
                    score >= 0.8
                      ? "h-full bg-green-500"
                      : "h-full bg-amber-500"
                  }
                  style={{
                    width: `${Math.max(
                      0,
                      Math.min(100, score * 100)
                    )}%`,
                  }}
                />
              </div>
            </div>
          )
        )}

        {result.actual_answer && (
          <div>
            <p className="mb-2 text-sm font-medium">
              Actual answer
            </p>

            <div className="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-md bg-muted p-3 text-sm">
              {result.actual_answer}
            </div>
          </div>
        )}

        {result.error && (
          <div className="rounded-md bg-destructive/10 p-3 text-sm text-destructive">
            {result.error}
          </div>
        )}
      </div>
    </details>
  );
}

function EvaluationWorkspace() {
  const [category, setCategory] =
    useState<EvaluationType>("llm");

  const [model, setModel] =
    useState<EvaluationModel>("fast-model");

  const [page, setPage] = useState(1);

  const [selectedRunId, setSelectedRunId] =
    useState("");

  const history = useEvaluationHistory(
    page,
    PAGE_SIZE
  );

  const runMutation = useRunEvaluation();

  const selectedRun = useEvaluationRun(
    selectedRunId
  );

  const run = selectedRun.data;
  const summary = run?.summary;

  async function handleRun() {
    try {
      const result = await runMutation.mutateAsync({
        category,
        model,
      });

      setSelectedRunId(result.id);
      setPage(1);

      toast.success("Evaluation completed");
    } catch {
      toast.error(
        "Evaluation request failed. Check history before retrying."
      );
    }
  }

  const metrics = summary
    ? [
        {
          label: "Pass Rate",
          value: formatScore(summary.pass_rate),
          icon: CheckCircle2,
        },
        {
          label: "Passed Cases",
          value: `${summary.passed}/${summary.total_cases}`,
          icon: Activity,
        },
        {
          label: "Known Cost",
          value: formatCost(summary.known_cost_usd),
          icon: DollarSign,
        },
        {
          label: "Average Latency",
          value: formatLatency(
            summary.average_latency_ms
          ),
          icon: Clock,
        },
      ]
    : [];

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center gap-3">
        <FlaskConical className="h-8 w-8" />

        <div>
          <h1 className="text-2xl font-bold">
            Evaluations
          </h1>

          <p className="text-sm text-muted-foreground">
            Benchmark AI quality, reliability and safety.
          </p>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>
            Run Evaluation
          </CardTitle>
        </CardHeader>

        <CardContent className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="space-y-2">
              <span className="text-sm font-medium">
                Evaluation Category
              </span>

              <select
                className="w-full rounded-md border bg-background p-2 text-sm"
                value={category}
                disabled={runMutation.isPending}
                onChange={(event) =>
                  setCategory(
                    event.target.value as EvaluationType
                  )
                }
              >
                {Object.entries(CATEGORY_LABELS).map(
                  ([value, label]) => (
                    <option
                      key={value}
                      value={value}
                    >
                      {label}
                    </option>
                  )
                )}
              </select>
            </label>

            <label className="space-y-2">
              <span className="text-sm font-medium">
                Model
              </span>

              <select
                className="w-full rounded-md border bg-background p-2 text-sm"
                value={model}
                disabled={
                  runMutation.isPending ||
                  category === "guardrail" ||
                  category === "agent"
                }
                onChange={(event) =>
                  setModel(
                    event.target.value as EvaluationModel
                  )
                }
              >
                <option value="fast-model">
                  fast-model
                </option>

                <option value="smart-model">
                  smart-model
                </option>

                <option value="gemini-model">
                  gemini-model
                </option>
              </select>
            </label>
          </div>

          <p className="text-xs text-muted-foreground">
            {category === "guardrail"
              ? "Guardrail tests do not require LLM calls."
              : category === "agent"
                ? "Agent tests use the configured orchestration models."
                : "Evaluation requests may consume tokens and incur provider costs."}
          </p>

          <Button
            onClick={handleRun}
            disabled={runMutation.isPending}
          >
            {runMutation.isPending ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Running evaluation...
              </>
            ) : (
              <>
                <Play className="mr-2 h-4 w-4" />
                Run Evaluation
              </>
            )}
          </Button>

          {runMutation.isPending && (
            <p className="text-sm text-muted-foreground">
              Executing benchmark cases. Agent evaluations
              may take several minutes.
            </p>
          )}
        </CardContent>
      </Card>

      {selectedRun.isLoading && (
        <div className="flex justify-center p-8">
          <Loader2 className="h-6 w-6 animate-spin" />
        </div>
      )}

      {selectedRun.isError && (
        <p className="text-sm text-destructive">
          Unable to load evaluation details.
        </p>
      )}

      {run && summary && (
        <>
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="text-xl font-semibold">
              {CATEGORY_LABELS[run.category]}
            </h2>

            <Badge variant="outline">
              Dataset v{run.dataset_version}
            </Badge>

            {run.model && (
              <Badge variant="secondary">
                {run.model}
              </Badge>
            )}
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map((metric) => {
              const Icon = metric.icon;

              return (
                <Card key={metric.label}>
                  <CardContent className="space-y-3 p-5">
                    <div className="flex items-center justify-between">
                      <span className="text-sm text-muted-foreground">
                        {metric.label}
                      </span>

                      <Icon className="h-4 w-4 text-muted-foreground" />
                    </div>

                    <p className="text-2xl font-bold">
                      {metric.value}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          <Card>
            <CardContent className="flex flex-wrap gap-6 p-5 text-sm">
              <span>
                Tokens:{" "}
                <strong>
                  {summary.total_tokens.toLocaleString()}
                </strong>
              </span>

              <span className="text-green-500">
                Passed: {summary.passed}
              </span>

              <span className="text-red-500">
                Failed: {summary.failed}
              </span>

              <span className="text-amber-500">
                Errors: {summary.errors}
              </span>

              {summary.unknown_cost_cases > 0 && (
                <span className="text-amber-500">
                  Unknown cost cases:{" "}
                  {summary.unknown_cost_cases}
                </span>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>
                Average Scores
              </CardTitle>
            </CardHeader>

            <CardContent className="space-y-4">
              {Object.entries(
                summary.average_scores
              ).map(([name, score]) => (
                <div key={name} className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>
                      {formatMetricName(name)}
                    </span>

                    <span className="font-medium">
                      {formatScore(score)}
                    </span>
                  </div>

                  <div className="h-2 overflow-hidden rounded-full bg-muted">
                    <div
                      className={
                        score >= 0.8
                          ? "h-full bg-green-500"
                          : "h-full bg-amber-500"
                      }
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, score * 100)
                        )}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>
                Test Results
              </CardTitle>
            </CardHeader>

            <CardContent className="space-y-3">
              {run.results.map((result) => (
                <ResultRow
                  key={result.case_id}
                  result={result}
                />
              ))}
            </CardContent>
          </Card>
        </>
      )}

      <Card>
        <CardHeader>
          <CardTitle>
            Evaluation History
          </CardTitle>
        </CardHeader>

        <CardContent>
          {history.isLoading && (
            <div className="flex justify-center p-8">
              <Loader2 className="h-6 w-6 animate-spin" />
            </div>
          )}

          {history.isError && (
            <p className="text-sm text-destructive">
              Unable to load evaluation history.
            </p>
          )}

          {history.data?.items.length === 0 && (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No evaluations have been executed yet.
            </p>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b text-left text-muted-foreground">
                  <th className="p-3">Category</th>
                  <th className="p-3">Model</th>
                  <th className="p-3">Pass Rate</th>
                  <th className="p-3">Cost</th>
                  <th className="p-3">Created</th>
                  <th className="p-3">Details</th>
                </tr>
              </thead>

              <tbody>
                {history.data?.items.map((item) => (
                  <tr
                    key={item.id}
                    className="border-b"
                  >
                    <td className="p-3 font-medium">
                      {CATEGORY_LABELS[item.category]}
                    </td>

                    <td className="p-3">
                      {item.model ?? "—"}
                    </td>

                    <td className="p-3">
                      {formatScore(
                        item.summary.pass_rate
                      )}
                    </td>

                    <td className="p-3">
                      {formatCost(
                        item.summary.known_cost_usd
                      )}
                    </td>

                    <td className="whitespace-nowrap p-3">
                      {new Date(
                        item.created_at
                      ).toLocaleString()}
                    </td>

                    <td className="p-3">
                      <Button
                        size="sm"
                        variant={
                          selectedRunId === item.id
                            ? "secondary"
                            : "outline"
                        }
                        onClick={() =>
                          setSelectedRunId(item.id)
                        }
                      >
                        View
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="mt-4 flex items-center justify-between">
            <p className="text-sm text-muted-foreground">
              Page {page} of{" "}
              {Math.max(
                1,
                Math.ceil(
                  (history.data?.total ?? 0) /
                    PAGE_SIZE
                )
              )}
            </p>

            <div className="flex gap-2">
              <Button
                size="sm"
                variant="outline"
                disabled={page === 1}
                onClick={() =>
                  setPage((previous) => previous - 1)
                }
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>

              <Button
                size="sm"
                variant="outline"
                disabled={
                  history.isFetching ||
                  page * PAGE_SIZE >=
                    (history.data?.total ?? 0)
                }
                onClick={() =>
                  setPage((previous) => previous + 1)
                }
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function Evaluations() {
  const {
    organizationId,
    hasAccess,
  } = useEvaluationAccess();

  if (!hasAccess) {
    return (
      <div className="p-8 text-center text-muted-foreground">
        Organization owner or admin access is required
        to execute evaluations.
      </div>
    );
  }

  return (
    <EvaluationWorkspace key={organizationId} />
  );
}