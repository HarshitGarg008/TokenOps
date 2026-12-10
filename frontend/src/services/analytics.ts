import api from "./api";

import type {
  AnalyticsSummary,
  ModelAnalytics,
  ProviderAnalytics,
  DailyUsage,
  TokenDistribution,
  LatencyAnalytics,
  UsageLog,
} from "@/types/analytics";

async function getAnalytics<T>(
  endpoint: string,
  organizationId: string,
  days: number
): Promise<T> {
  const { data } = await api.get<T>(
    `/analytics/${endpoint}`,
    {
      params: {
        organization_id: organizationId,
        days,
      },
    }
  );

  return data;
}

export const analyticsService = {
  getSummary(organizationId: string, days = 30) {
    return getAnalytics<AnalyticsSummary>(
      "summary", organizationId, days
    );
  },

  getCostByModel(organizationId: string, days = 30) {
    return getAnalytics<ModelAnalytics[]>(
      "cost-by-model", organizationId, days
    );
  },

  getCostByProvider(organizationId: string, days = 30) {
    return getAnalytics<ProviderAnalytics[]>(
      "cost-by-provider", organizationId, days
    );
  },

  getDailyUsage(organizationId: string, days = 30) {
    return getAnalytics<DailyUsage[]>(
      "daily-usage", organizationId, days
    );
  },

  getTokenDistribution(organizationId: string, days = 30) {
    return getAnalytics<TokenDistribution>(
      "token-distribution", organizationId, days
    );
  },

  getLatency(organizationId: string, days = 30) {
    return getAnalytics<LatencyAnalytics>(
      "latency", organizationId, days
    );
  },

  async getUsageLogs(
    organizationId: string,
    limit = 20,
    offset = 0
  ) {
    const { data } = await api.get<UsageLog[]>(
      "/usage/logs",
      {
        params: {
          organization_id: organizationId,
          limit,
          offset,
        },
      }
    );

    return data;
  },
};