import { useQuery } from "@tanstack/react-query";

import { useAuth } from "./useAuth";
import { analyticsService } from "@/services/analytics";

export function useAnalytics(days = 30) {
  const { organization } = useAuth();

  const organizationId = organization?.id ?? "";

  const enabled =
    !!organizationId &&
    (organization?.role === "owner" ||
      organization?.role === "admin");

  const options = {
    enabled,
    staleTime: 30000,
    refetchInterval: 60000,
  };

  const summary = useQuery({
    queryKey: ["analytics", organizationId, days, "summary"],
    queryFn: () =>
      analyticsService.getSummary(organizationId, days),
    ...options,
  });

  const dailyUsage = useQuery({
    queryKey: ["analytics", organizationId, days, "daily"],
    queryFn: () =>
      analyticsService.getDailyUsage(organizationId, days),
    ...options,
  });

  const models = useQuery({
    queryKey: ["analytics", organizationId, days, "models"],
    queryFn: () =>
      analyticsService.getCostByModel(organizationId, days),
    ...options,
  });

  const providers = useQuery({
    queryKey: ["analytics", organizationId, days, "providers"],
    queryFn: () =>
      analyticsService.getCostByProvider(organizationId, days),
    ...options,
  });

  const tokens = useQuery({
    queryKey: ["analytics", organizationId, days, "tokens"],
    queryFn: () =>
      analyticsService.getTokenDistribution(organizationId, days),
    ...options,
  });

  const latency = useQuery({
    queryKey: ["analytics", organizationId, days, "latency"],
    queryFn: () =>
      analyticsService.getLatency(organizationId, days),
    ...options,
  });

  return {
    summary,
    dailyUsage,
    models,
    providers,
    tokens,
    latency,
    hasAccess: enabled,
  };
}

export function useUsageLogs(page: number, limit = 20) {
  const { organization } = useAuth();

  const organizationId = organization?.id ?? "";

  return useQuery({
    queryKey: [
      "usage",
      organizationId,
      page,
      limit,
    ],

    queryFn: () =>
      analyticsService.getUsageLogs(
        organizationId,
        limit,
        page * limit
      ),

    enabled:
      !!organizationId &&
      (organization?.role === "owner" ||
        organization?.role === "admin"),

    staleTime: 15000,
    refetchInterval: 60000,
  });
}