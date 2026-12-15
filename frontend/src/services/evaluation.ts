import api from "@/services/api";

import type {
  EvaluationRun,
  EvaluationRunList,
  EvaluationRunRequest,
} from "@/types/evaluation";

export const evaluationService = {
  async run(
    organizationId: string,
    payload: EvaluationRunRequest
  ): Promise<EvaluationRun> {
    const { data } = await api.post<EvaluationRun>(
      `/organizations/${organizationId}/evaluations/run`,
      payload,
      {
        timeout: 600000,
      }
    );

    return data;
  },

  async list(
    organizationId: string,
    page = 1,
    pageSize = 20
  ): Promise<EvaluationRunList> {
    const { data } = await api.get<EvaluationRunList>(
      `/organizations/${organizationId}/evaluations`,
      {
        params: {
          page,
          page_size: pageSize,
        },
      }
    );

    return data;
  },

  async get(
    organizationId: string,
    runId: string
  ): Promise<EvaluationRun> {
    const { data } = await api.get<EvaluationRun>(
      `/organizations/${organizationId}/evaluations/${runId}`
    );

    return data;
  },
};