import { useState } from "react";

import {
  DollarSign,
  Activity,
  Layers,
  Clock,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";

import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Legend,
} from "recharts";

import { useAuth } from "@/hooks/useAuth";
import { useAnalytics } from "@/hooks/useAnalytics";

import MetricCard from "@/components/dashboard/MetricCard";
import ChartCard from "@/components/dashboard/ChartCard";

import { Button } from "@/components/ui/button";

const tooltipStyle = {
  backgroundColor: "#111827",
  border: "1px solid #334155",
  borderRadius: "8px",
  color: "#ffffff",
};

export default function Dashboard() {
  const [days, setDays] = useState(30);

  const { organization } = useAuth();

  const {
    summary,
    dailyUsage,
    tokens,
    hasAccess,
  } = useAnalytics(days);

  const stats = summary.data;

  const dailyData = (dailyUsage.data ?? []).map((item) => ({
    ...item,
    cost: Number(item.total_cost_usd),
  }));

  const tokenData = [
    {
      name: "Prompt tokens",
      value: tokens.data?.prompt_tokens ?? 0,
      fill: "#818cf8",
    },
    {
      name: "Completion tokens",
      value: tokens.data?.completion_tokens ?? 0,
      fill: "#38bdf8",
    },
  ];

  async function refreshDashboard() {
    await Promise.all([
      summary.refetch(),
      dailyUsage.refetch(),
      tokens.refetch(),
    ]);
  }

  if (!hasAccess) {
    return (
      <div className="flex flex-col items-center gap-4 py-24 text-slate-400">
        <ShieldAlert className="size-12 text-indigo-400" />
        <h2 className="text-xl font-semibold">
          Analytics access restricted
        </h2>
        <p>Organization owner or admin access is required.</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">
            Overview
          </h1>

          <p className="mt-2 text-slate-400">
            Monitor AI usage across {organization?.name}.
          </p>
        </div>

        <div className="flex items-center gap-3">

          <select
            aria-label="Analytics date range"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-[#111827] px-4 py-2 text-sm"
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
          </select>

          <Button
            variant="outline"
            onClick={refreshDashboard}
            disabled={summary.isFetching}
          >
            <RefreshCw
              className={`size-4 ${
                summary.isFetching ? "animate-spin" : ""
              }`}
            />
            Refresh
          </Button>

        </div>
      </div>

      {summary.isError && (
        <div className="rounded-lg border border-red-900 bg-red-950/30 p-4 text-sm text-red-400">
          Failed to load summary metrics. Try refreshing.
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 xl:grid-cols-4">

        <MetricCard
          title="Total Estimated Cost"
          value={
            stats
              ? `$${Number(stats.total_cost_usd).toFixed(6)}`
              : "—"
          }
          description={`Last ${days} days`}
          icon={DollarSign}
          loading={summary.isLoading}
        />

        <MetricCard
          title="Total Requests"
          value={stats?.total_requests.toLocaleString() ?? "—"}
          description={
            stats
              ? `${stats.successful_requests} successful`
              : undefined
          }
          icon={Activity}
          loading={summary.isLoading}
        />

        <MetricCard
          title="Total Tokens"
          value={stats?.total_tokens.toLocaleString() ?? "—"}
          description="Prompt + completion"
          icon={Layers}
          loading={summary.isLoading}
        />

        <MetricCard
          title="Average Latency"
          value={
            stats
              ? `${stats.average_latency_ms.toFixed(0)} ms`
              : "—"
          }
          description="Average recorded request latency"
          icon={Clock}
          loading={summary.isLoading}
        />

      </div>

      {!!stats?.unknown_cost_requests && (
        <div className="rounded-lg border border-amber-900 bg-amber-950/20 p-4 text-sm text-amber-400">
          Pricing is unavailable for {stats.unknown_cost_requests} requests.
          The displayed cost excludes those requests.
        </div>
      )}

      <ChartCard
        title="Daily AI Spending"
        description="Estimated inference cost in USD"
        loading={dailyUsage.isLoading}
        error={dailyUsage.isError}
        empty={dailyData.length === 0}
      >
        <ResponsiveContainer width="100%" height={300}>

          <AreaChart data={dailyData}>

            <defs>
              <linearGradient id="costGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#818cf8" stopOpacity={0.4} />
                <stop offset="95%" stopColor="#818cf8" stopOpacity={0} />
              </linearGradient>
            </defs>

            <CartesianGrid
              stroke="#253044"
              strokeDasharray="3 3"
              vertical={false}
            />

            <XAxis
              dataKey="date"
              stroke="#94a3b8"
              fontSize={12}
              tickFormatter={(value) => String(value).slice(5)}
            />

            <YAxis
              stroke="#94a3b8"
              fontSize={12}
              tickFormatter={(value) => `$${value}`}
            />

            <Tooltip contentStyle={tooltipStyle} />

            <Area
              type="monotone"
              dataKey="cost"
              name="Estimated cost (USD)"
              stroke="#818cf8"
              strokeWidth={2}
              fill="url(#costGradient)"
            />

          </AreaChart>

        </ResponsiveContainer>
      </ChartCard>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <ChartCard
          title="Token Consumption"
          description="Daily prompt and completion tokens"
          loading={dailyUsage.isLoading}
          error={dailyUsage.isError}
          empty={dailyData.length === 0}
        >
          <ResponsiveContainer width="100%" height={300}>

            <AreaChart data={dailyData}>

              <CartesianGrid stroke="#253044" strokeDasharray="3 3" />

              <XAxis
                dataKey="date"
                stroke="#94a3b8"
                fontSize={12}
                tickFormatter={(value) => String(value).slice(5)}
              />

              <YAxis stroke="#94a3b8" fontSize={12} />

              <Tooltip contentStyle={tooltipStyle} />

              <Legend />

              <Area
                type="monotone"
                dataKey="total_prompt_tokens"
                name="Prompt tokens"
                stackId="tokens"
                stroke="#818cf8"
                fill="#818cf8"
                fillOpacity={0.3}
              />

              <Area
                type="monotone"
                dataKey="total_completion_tokens"
                name="Completion tokens"
                stackId="tokens"
                stroke="#38bdf8"
                fill="#38bdf8"
                fillOpacity={0.3}
              />

            </AreaChart>

          </ResponsiveContainer>
        </ChartCard>

        <ChartCard
          title="Token Distribution"
          description="Input versus output token usage"
          loading={tokens.isLoading}
          error={tokens.isError}
          empty={!tokens.data?.total_tokens}
        >
          <ResponsiveContainer width="100%" height={300}>

            <PieChart>

              <Pie
                data={tokenData}
                dataKey="value"
                nameKey="name"
                innerRadius={70}
                outerRadius={100}
                paddingAngle={3}
              />

              <Tooltip contentStyle={tooltipStyle} />

              <Legend />

            </PieChart>

          </ResponsiveContainer>
        </ChartCard>

      </div>

    </div>
  );
}