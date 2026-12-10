import { useState } from "react";

import {
  BarChart,
  Bar,
  CartesianGrid,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Legend,
} from "recharts";

import { useAnalytics } from "@/hooks/useAnalytics";
import ChartCard from "@/components/dashboard/ChartCard";

const COLORS = [
  "#818cf8",
  "#38bdf8",
  "#34d399",
  "#f59e0b",
  "#f472b6",
];

const tooltipStyle = {
  backgroundColor: "#111827",
  border: "1px solid #334155",
  borderRadius: "8px",
  color: "#ffffff",
};

export default function Analytics() {
  const [days, setDays] = useState(30);

  const {
    models,
    providers,
    latency,
    hasAccess,
  } = useAnalytics(days);

  const modelData = (models.data ?? []).map((item) => ({
    ...item,
    cost: Number(item.total_cost_usd),
    name: item.model.split("/").pop() ?? item.model,
  }));

  const providerData = (providers.data ?? []).map((item, index) => ({
    name: item.provider,
    value: Number(item.total_cost_usd),
    fill: COLORS[index % COLORS.length],
  }));

  const latencyData = latency.data
    ? [
        { name: "Average", value: latency.data.average_latency_ms },
        { name: "Minimum", value: latency.data.min_latency_ms },
        { name: "P50", value: latency.data.p50_latency_ms },
        { name: "P95", value: latency.data.p95_latency_ms },
        { name: "P99", value: latency.data.p99_latency_ms },
        { name: "Maximum", value: latency.data.max_latency_ms },
      ]
    : [];

  if (!hasAccess) {
    return (
      <p className="text-slate-400">
        Organization owner or admin access is required.
      </p>
    );
  }

  return (
    <div className="space-y-8">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">
            Analytics
          </h1>

          <p className="mt-2 text-slate-400">
            Analyze model performance and provider spending.
          </p>
        </div>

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

      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">

        <ChartCard
          title="Cost by Model"
          description="Estimated spending per actual model"
          loading={models.isLoading}
          error={models.isError}
          empty={modelData.length === 0}
        >
          <ResponsiveContainer width="100%" height={320}>

            <BarChart data={modelData} layout="vertical">

              <CartesianGrid stroke="#253044" strokeDasharray="3 3" />

              <XAxis
                type="number"
                stroke="#94a3b8"
                fontSize={12}
              />

              <YAxis
                type="category"
                dataKey="name"
                width={130}
                stroke="#94a3b8"
                fontSize={11}
              />

              <Tooltip contentStyle={tooltipStyle} />

              <Bar
                dataKey="cost"
                name="Estimated cost (USD)"
                fill="#818cf8"
                radius={[0, 4, 4, 0]}
              />

            </BarChart>

          </ResponsiveContainer>
        </ChartCard>

        <ChartCard
          title="Cost by Provider"
          description="Estimated spending distribution"
          loading={providers.isLoading}
          error={providers.isError}
          empty={!providerData.some((item) => item.value > 0)}
        >
          <ResponsiveContainer width="100%" height={320}>

            <PieChart>

              <Pie
                data={providerData}
                dataKey="value"
                nameKey="name"
                innerRadius={65}
                outerRadius={105}
                paddingAngle={3}
              />

              <Tooltip contentStyle={tooltipStyle} />

              <Legend />

            </PieChart>

          </ResponsiveContainer>
        </ChartCard>

      </div>

      <ChartCard
        title="Latency Analysis"
        description="Request latency and percentiles in milliseconds"
        loading={latency.isLoading}
        error={latency.isError}
        empty={!latencyData.some((item) => item.value > 0)}
      >
        <ResponsiveContainer width="100%" height={300}>

          <BarChart data={latencyData}>

            <CartesianGrid stroke="#253044" strokeDasharray="3 3" />

            <XAxis dataKey="name" stroke="#94a3b8" />

            <YAxis stroke="#94a3b8" />

            <Tooltip contentStyle={tooltipStyle} />

            <Bar
              dataKey="value"
              name="Latency (ms)"
              fill="#38bdf8"
              radius={[5, 5, 0, 0]}
            />

          </BarChart>

        </ResponsiveContainer>
      </ChartCard>

      <section className="rounded-xl border border-slate-800 bg-[#111827] p-5">

        <h2 className="mb-5 text-lg font-semibold">
          Model Performance
        </h2>

        {models.isLoading ? (
          <p className="text-slate-400">Loading models...</p>
        ) : models.isError ? (
          <p className="text-red-400">Failed to load models.</p>
        ) : modelData.length === 0 ? (
          <p className="text-slate-400">No model usage recorded.</p>
        ) : (
          <div className="overflow-x-auto">

            <table className="w-full text-left text-sm">

              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  {[
                    "Model",
                    "Requests",
                    "Tokens",
                    "Estimated Cost",
                    "Unknown Cost",
                    "Avg. Latency",
                  ].map((heading) => (
                    <th key={heading} className="whitespace-nowrap p-3">
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>
                {modelData.map((model) => (
                  <tr
                    key={model.model}
                    className="border-b border-slate-800"
                  >
                    <td className="p-3">{model.model}</td>

                    <td className="p-3">
                      {model.total_requests.toLocaleString()}
                    </td>

                    <td className="p-3">
                      {model.total_tokens.toLocaleString()}
                    </td>

                    <td className="p-3 text-emerald-400">
                      ${model.cost.toFixed(6)}
                    </td>

                    <td className="p-3">
                      {model.unknown_cost_requests}
                    </td>

                    <td className="p-3">
                      {model.average_latency_ms.toFixed(0)} ms
                    </td>
                  </tr>
                ))}
              </tbody>

            </table>

          </div>
        )}

      </section>

    </div>
  );
}