import {
  FileText,
  CheckCircle2,
  Clock,
  Layers,
  AlertCircle,
  Database,
} from "lucide-react";

import { Card } from "@/components/ui/card";

import type {
  DocumentResponse,
} from "@/types/knowledge";

interface KnowledgeStatsProps {
  documents: DocumentResponse[];
}

export default function KnowledgeStats({
  documents,
}: KnowledgeStatsProps) {
  const totalDocuments = documents.length;

  const readyDocuments = documents.filter(
    (document) => document.status === "ready"
  ).length;

  const pendingDocuments = documents.filter(
    (document) =>
      document.status === "pending" ||
      document.status === "processing"
  ).length;

  const failedDocuments = documents.filter(
    (document) => document.status === "failed"
  ).length;

  const totalChunks = documents.reduce(
    (total, document) => total + document.chunk_count,
    0
  );

  const totalSize = documents.reduce(
    (total, document) => total + document.file_size_bytes,
    0
  );

  const stats = [
    {
      label: "Documents",
      value: totalDocuments,
      icon: FileText,
      color: "text-blue-500",
    },
    {
      label: "Ready",
      value: readyDocuments,
      icon: CheckCircle2,
      color: "text-green-500",
    },
    {
      label: "Pending / Processing",
      value: pendingDocuments,
      icon: Clock,
      color: "text-yellow-500",
    },
    {
      label: "Failed",
      value: failedDocuments,
      icon: AlertCircle,
      color: "text-red-500",
    },
    {
      label: "Total Chunks",
      value: totalChunks,
      icon: Layers,
      color: "text-purple-500",
    },
    {
      label: "Storage",
      value: `${(totalSize / (1024 * 1024)).toFixed(2)} MB`,
      icon: Database,
      color: "text-cyan-500",
    },
  ];

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {stats.map((stat) => {
        const Icon = stat.icon;

        return (
          <Card key={stat.label} className="p-4">
            <div className="flex items-center justify-between">
              <p className="text-sm text-muted-foreground">
                {stat.label}
              </p>

              <Icon
                className={`h-5 w-5 ${stat.color}`}
              />
            </div>

            <p className="mt-3 text-2xl font-bold">
              {stat.value}
            </p>
          </Card>
        );
      })}
    </div>
  );
}