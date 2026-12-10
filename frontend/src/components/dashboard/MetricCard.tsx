import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  title: string;
  value: string | number;
  description?: string;
  icon: LucideIcon;
  loading?: boolean;
}

export default function MetricCard({
  title,
  value,
  description,
  icon: Icon,
  loading = false,
}: MetricCardProps) {
  return (
    <div className="rounded-xl border border-slate-800 bg-[#111827] p-5">

      <div className="flex items-center justify-between">
        <p className="text-sm text-slate-400">
          {title}
        </p>

        <div className="rounded-lg bg-indigo-500/10 p-2">
          <Icon className="size-5 text-indigo-400" />
        </div>
      </div>

      {loading ? (
        <div className="mt-4 h-9 w-32 animate-pulse rounded bg-slate-800" />
      ) : (
        <p className="mt-4 text-3xl font-bold tracking-tight">
          {value}
        </p>
      )}

      {description && (
        <p className="mt-2 text-xs text-slate-500">
          {description}
        </p>
      )}

    </div>
  );
}