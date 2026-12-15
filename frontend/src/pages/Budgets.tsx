import { useState, type FormEvent } from "react";

import {
  Wallet,
  DollarSign,
  CreditCard,
  ChartPie,
  AlertTriangle,
  ShieldAlert,
  CheckCircle,
  Loader2,
  RefreshCw,
} from "lucide-react";

import axios from "axios";
import { toast } from "sonner";

import {
  useQuery,
  useMutation,
  useQueryClient,
} from "@tanstack/react-query";

import { useAuth } from "@/hooks/useAuth";
import { budgetService } from "@/services/budget";

import type {
  BudgetResponse,
  BudgetUpdate,
} from "@/types/budget";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";


function formatCurrency(
  value: string | number | null
) {
  if (value === null) return "Not configured";

  return `$${Number(value).toFixed(6)}`;
}


function BudgetSettings({
  budget,
}: {
  budget: BudgetResponse;
}) {

  const queryClient = useQueryClient();

  const [amount, setAmount] = useState(
    budget.monthly_budget_usd?.toString() ?? ""
  );

  const [enabled, setEnabled] = useState(
    budget.budget_enabled
  );

  const mutation = useMutation({

    mutationFn: (payload: BudgetUpdate) =>
      budgetService.updateBudget(
        budget.organization_id,
        payload
      ),

    onSuccess: (updatedBudget) => {

      queryClient.setQueryData(
        ["budget", budget.organization_id],
        updatedBudget
      );

      toast.success("Budget settings updated");
    },

    onError: (error) => {

      const detail = axios.isAxiosError(error)
        ? error.response?.data?.detail
        : null;

      toast.error(
        typeof detail === "string"
          ? detail
          : "Failed to update budget"
      );
    },

  });


  function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {

    event.preventDefault();

    const value = amount.trim();

    if (
      (enabled || value !== "") &&
      (
        !Number.isFinite(Number(value)) ||
        Number(value) <= 0
      )
    ) {

      toast.error("Enter a valid positive budget");

      return;
    }

    mutation.mutate({
      monthly_budget_usd: value || null,
      budget_enabled: enabled,
    });
  }


  return (
    <section className="space-y-5 rounded-xl border border-slate-800 bg-[#111827] text-white p-6">

      <h2 className="text-lg font-semibold">
        Budget Settings
      </h2>

      <form
        onSubmit={handleSubmit}
        className="space-y-5"
      >

        <div className="space-y-2">

          <Label htmlFor="monthly-budget">
            Monthly Budget (USD)
          </Label>

          <Input
            id="monthly-budget"
            type="number"
            min="0.000001"
            max="999999999999.999999"
            step="0.000001"
            value={amount}
            onChange={(event) =>
              setAmount(event.target.value)
            }
            placeholder="100.00"
            disabled={mutation.isPending}
            required={enabled}
          />

        </div>

        <label className="flex items-center gap-3">

          <input
            type="checkbox"
            checked={enabled}
            disabled={mutation.isPending}
            onChange={(event) =>
              setEnabled(event.target.checked)
            }
            className="size-4 accent-indigo-500"
          />

          <span className="text-sm">
            Enable budget enforcement
          </span>

        </label>

        <p className="text-xs text-slate-400">
          Paid inference is blocked when recorded
          monthly spending reaches the budget.
          Cached responses remain available.
          Spending may exceed the limit due to
          in-flight requests.
        </p>

        <Button
          type="submit"
          disabled={mutation.isPending}
          className="bg-indigo-600 text-white hover:bg-indigo-500"
        >

          {mutation.isPending && (
            <Loader2 className="size-4 animate-spin" />
          )}

          Save Budget

        </Button>

      </form>

    </section>
  );
}


function BudgetWorkspace({
  organizationId,
}: {
  organizationId: string;
}) {

  const budgetQuery = useQuery({

    queryKey: ["budget", organizationId],

    queryFn: () =>
      budgetService.getBudget(organizationId),

    refetchInterval: 30000,

  });


  if (budgetQuery.isLoading) {

    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="size-8 animate-spin text-indigo-400" />
      </div>
    );
  }


  if (budgetQuery.isError || !budgetQuery.data) {

    return (
      <div className="space-y-4">

        <p className="text-red-400">
          Failed to load organization budget.
        </p>

        <Button
          variant="outline"
          onClick={() => budgetQuery.refetch()}
        >
          Retry
        </Button>

      </div>
    );
  }


  const budget = budgetQuery.data;

  const utilization =
    budget.utilization_percentage ?? 0;

  const progress = Math.min(
    100,
    Math.max(0, utilization)
  );

  const metrics = [
    {
      label: "Monthly Budget",
      value: formatCurrency(
        budget.monthly_budget_usd
      ),
      icon: Wallet,
      color: "text-indigo-400",
    },
    {
      label: "Current Spending",
      value: formatCurrency(
        budget.current_spending_usd
      ),
      icon: DollarSign,
      color: "text-emerald-400",
    },
    {
      label: "Remaining Budget",
      value: formatCurrency(
        budget.remaining_budget_usd
      ),
      icon: CreditCard,
      color: "text-sky-400",
    },
    {
      label: "Budget Utilization",
      value:
        budget.utilization_percentage === null
          ? "—"
          : `${utilization.toFixed(2)}%`,
      icon: ChartPie,
      color: "text-violet-400",
    },
  ];


  return (
    <div className="space-y-6">

      {/* Header */}

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>

          <h1 className="text-3xl font-bold">
            Budget Management
          </h1>

          <p className="mt-2 text-slate-400">
            Monitor and control organization AI spending.
          </p>

        </div>

        <Button
          variant="outline"
          disabled={budgetQuery.isFetching}
          onClick={() => budgetQuery.refetch()}
        >

          <RefreshCw
            className={`size-4 ${
              budgetQuery.isFetching
                ? "animate-spin"
                : ""
            }`}
          />

          Refresh

        </Button>

      </div>

      {/* Budget metrics */}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        {metrics.map((metric) => {

          const Icon = metric.icon;

          return (
            <div
              key={metric.label}
              className="rounded-xl border border-slate-800 bg-[#111827] text-white p-5"
            >

              <div className="flex items-center justify-between">

                <p className="text-sm text-slate-400">
                  {metric.label}
                </p>

                <Icon
                  className={`size-5 ${metric.color}`}
                />

              </div>

              <p className="mt-3 break-all text-xl font-bold">
                {metric.value}
              </p>

            </div>
          );
        })}

      </div>

      {/* Spending progress */}

      <section className="space-y-5 rounded-xl border border-slate-800 bg-[#111827] text-white p-6">

        <div className="flex items-center justify-between">

          <h2 className="font-semibold">
            Monthly Budget Consumption
          </h2>

          <span className="text-sm text-slate-400">
            {utilization.toFixed(2)}%
          </span>

        </div>

        <div className="h-3 overflow-hidden rounded-full bg-slate-800">

          <div
            style={{ width: `${progress}%` }}
            className={`h-full rounded-full transition-all ${
              budget.budget_exhausted
                ? "bg-red-500"
                : budget.warning_triggered
                  ? "bg-amber-500"
                  : "bg-indigo-500"
            }`}
          />

        </div>

        {!budget.budget_enabled ? (

          <p className="text-sm text-slate-400">
            Budget enforcement is disabled.
          </p>

        ) : budget.budget_exhausted ? (

          <div className="flex items-center gap-2 text-sm text-red-400">

            <ShieldAlert className="size-5" />

            Monthly budget exhausted.
            Paid inference is blocked.

          </div>

        ) : budget.unknown_cost_requests > 0 ? (

          <div className="flex items-center gap-2 text-sm text-amber-400">

            <AlertTriangle className="size-5" />

            Paid inference is blocked because
            total spending cannot be verified.

          </div>

        ) : budget.warning_triggered ? (

          <div className="flex items-center gap-2 text-sm text-amber-400">

            <AlertTriangle className="size-5" />

            Organization spending has reached
            the budget warning threshold.

          </div>

        ) : (

          <div className="flex items-center gap-2 text-sm text-emerald-400">

            <CheckCircle className="size-5" />

            Within recorded budget.
            Paid inference is allowed.

          </div>

        )}

        {budget.unknown_cost_requests > 0 && (

          <p className="text-xs text-amber-400">

            {budget.unknown_cost_requests} requests
            have unknown pricing.
            Displayed spending excludes these requests.

          </p>

        )}

        <div className="border-t border-slate-800 pt-4">

          <p className="text-xs text-slate-400">
            Budget period (UTC)
          </p>

          <p className="mt-1 text-sm">

            {new Date(
              budget.period_start
            ).toLocaleDateString("en-US", {
              timeZone: "UTC",
            })}

            {" — "}

            {new Date(
              budget.period_end
            ).toLocaleDateString("en-US", {
              timeZone: "UTC",
            })}

            {" (end exclusive)"}

          </p>

        </div>

      </section>

      <BudgetSettings
        key={`${organizationId}:${budget.monthly_budget_usd}:${budget.budget_enabled}`}
        budget={budget}
      />

    </div>
  );
}


export default function Budgets() {

  const { organization } = useAuth();

  if (
    !organization ||
    !["owner", "admin"].includes(organization.role)
  ) {

    return (
      <p className="text-slate-400">
        Organization owner or admin access is required.
      </p>
    );
  }

  return (
    <BudgetWorkspace
      key={organization.id}
      organizationId={organization.id}
    />
  );
}