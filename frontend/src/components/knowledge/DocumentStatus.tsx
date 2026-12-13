import {
  Clock,
  Loader2,
  CheckCircle2,
  AlertCircle,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";

import type {
  DocumentStatus as DocumentStatusType,
} from "@/types/knowledge";

interface DocumentStatusProps {
  status: DocumentStatusType;
}

const statusConfig = {
  pending: {
    label: "Pending",
    icon: Clock,
    className:
      "border-yellow-500/30 bg-yellow-500/10 text-yellow-500",
  },

  processing: {
    label: "Processing",
    icon: Loader2,
    className:
      "border-blue-500/30 bg-blue-500/10 text-blue-500",
  },

  ready: {
    label: "Ready",
    icon: CheckCircle2,
    className:
      "border-green-500/30 bg-green-500/10 text-green-500",
  },

  failed: {
    label: "Failed",
    icon: AlertCircle,
    className:
      "border-red-500/30 bg-red-500/10 text-red-500",
  },
};

export default function DocumentStatus({
  status,
}: DocumentStatusProps) {
  const config = statusConfig[status];

  const Icon = config.icon;

  return (
    <Badge
      variant="outline"
      className={config.className}
    >
      <Icon
        className={`mr-1 h-3 w-3 ${
          status === "processing" ? "animate-spin" : ""
        }`}
      />

      {config.label}
    </Badge>
  );
}