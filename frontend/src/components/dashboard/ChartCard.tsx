// This component handles loading, error and empty states consistently across all charts.

import type { ReactNode } from "react";
import { Loader2, ChartNoAxesCombined } from "lucide-react";

interface ChartCardProps {
  title: string;
  description?: string;
  loading?: boolean;
  error?: boolean;
  empty?: boolean;
  children: ReactNode;
}

export default function ChartCard({
  title,
  description,
  loading = false,
  error = false,
  empty = false,
  children,
}: ChartCardProps) {
  return (
    <section className="min-w-0 rounded-xl border border-slate-800 bg-[#111827] p-5">

      <h2 className="text-lg font-semibold">
        {title}
      </h2>

      {description && (
        <p className="mt-1 text-sm text-slate-500">
          {description}
        </p>
      )}

      <div className="mt-6">

        {loading ? (
          <div className="flex h-64 items-center justify-center">
            <Loader2 className="size-7 animate-spin text-indigo-400" />
          </div>
        ) : error ? (
          <div className="flex h-64 items-center justify-center text-red-400">
            Failed to load analytics.
          </div>
        ) : empty ? (
          <div className="flex h-64 flex-col items-center justify-center gap-3 text-slate-500">
            <ChartNoAxesCombined className="size-10" />
            <p className="text-sm">
              No usage data available.
            </p>
          </div>
        ) : (
          children
        )}

      </div>
    </section>
  );
}