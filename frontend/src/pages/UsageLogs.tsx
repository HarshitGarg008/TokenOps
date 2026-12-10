import { useState } from "react";

import {
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  Loader2,
} from "lucide-react";

import { useAuth } from "@/hooks/useAuth";
import { useUsageLogs } from "@/hooks/useAnalytics";

import { Button } from "@/components/ui/button";

const PAGE_SIZE = 20;

function UsageTable() {
  const [page, setPage] = useState(0);

  const logs = useUsageLogs(page, PAGE_SIZE);

  const records = logs.data ?? [];

  return (
    <div className="space-y-6">

      <div className="flex flex-wrap items-center justify-between gap-4">

        <div>
          <h1 className="text-3xl font-bold">
            Usage Logs
          </h1>

          <p className="mt-2 text-slate-400">
            Inspect recorded LLM gateway requests.
          </p>
        </div>

        <Button
          variant="outline"
          onClick={() => logs.refetch()}
          disabled={logs.isFetching}
        >
          <RefreshCw
            className={`size-4 ${
              logs.isFetching ? "animate-spin" : ""
            }`}
          />
          Refresh
        </Button>

      </div>

      <section className="overflow-hidden rounded-xl border border-slate-800 bg-[#111827]">

        {logs.isLoading ? (
          <div className="flex h-64 items-center justify-center">
            <Loader2 className="size-8 animate-spin text-indigo-400" />
          </div>
        ) : logs.isError ? (
          <div className="p-10 text-center text-red-400">
            Failed to load usage logs.
          </div>
        ) : records.length === 0 ? (
          <div className="p-10 text-center text-slate-400">
            No usage records on this page.
          </div>
        ) : (
          <div className="overflow-x-auto">

            <table className="w-full text-left text-sm">

              <thead className="bg-slate-900 text-slate-400">
                <tr>
                  {[
                    "Timestamp",
                    "Request ID",
                    "Requested Model",
                    "Actual Model",
                    "Provider",
                    "Tokens",
                    "Cost",
                    "Latency",
                    "Status",
                  ].map((heading) => (
                    <th
                      key={heading}
                      className="whitespace-nowrap p-4 font-medium"
                    >
                      {heading}
                    </th>
                  ))}
                </tr>
              </thead>

              <tbody>

                {records.map((log) => (
                  <tr
                    key={log.id}
                    className="border-t border-slate-800 hover:bg-slate-800/30"
                  >

                    <td className="whitespace-nowrap p-4 text-slate-400">
                      {new Date(log.created_at).toLocaleString()}
                    </td>

                    <td
                      className="p-4 font-mono text-xs"
                      title={log.request_id}
                    >
                      {log.request_id.slice(0, 8)}...
                    </td>

                    <td className="whitespace-nowrap p-4">
                      {log.requested_model}
                    </td>

                    <td className="whitespace-nowrap p-4">
                      {log.actual_model ?? "—"}
                    </td>

                    <td className="p-4 capitalize">
                      {log.provider ?? "Unknown"}
                    </td>

                    <td className="p-4">
                      {log.total_tokens?.toLocaleString() ?? "—"}
                    </td>

                    <td className="p-4 text-emerald-400">
                      {log.cost_usd === null
                        ? "Unknown"
                        : `$${Number(log.cost_usd).toFixed(6)}`}
                    </td>

                    <td className="whitespace-nowrap p-4">
                      {log.latency_ms.toFixed(0)} ms
                    </td>

                    <td className="p-4">

                      <span
                        title={log.error_code ?? undefined}
                        className={`rounded-full px-2.5 py-1 text-xs font-medium ${
                          log.status === "success"
                            ? "bg-emerald-500/10 text-emerald-400"
                            : "bg-red-500/10 text-red-400"
                        }`}
                      >
                        {log.status}
                      </span>

                    </td>

                  </tr>
                ))}

              </tbody>

            </table>

          </div>
        )}

        <div className="flex items-center justify-between border-t border-slate-800 p-4">

          <p className="text-sm text-slate-400">
            Page {page + 1}
            {" · "}
            {records.length} records
          </p>

          <div className="flex gap-2">

            <Button
              variant="outline"
              disabled={page === 0 || logs.isFetching}
              onClick={() => setPage((previous) => previous - 1)}
            >
              <ChevronLeft className="size-4" />
              Previous
            </Button>

            <Button
              variant="outline"
              disabled={
                records.length < PAGE_SIZE ||
                logs.isFetching ||
                logs.isError
              }
              onClick={() => setPage((previous) => previous + 1)}
            >
              Next
              <ChevronRight className="size-4" />
            </Button>

          </div>

        </div>

      </section>

    </div>
  );
}

export default function UsageLogs() {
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

  return <UsageTable key={organization.id} />;
}