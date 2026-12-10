import api from "@/services/api";

import type {
  BudgetResponse,
  BudgetUpdate,
} from "@/types/budget";


export const budgetService = {

  async getBudget(
    organizationId: string
  ): Promise<BudgetResponse> {

    const response = await api.get<BudgetResponse>(
      `/organizations/${organizationId}/budget`
    );

    return response.data;
  },

  async updateBudget(
    organizationId: string,
    payload: BudgetUpdate
  ): Promise<BudgetResponse> {

    const response = await api.put<BudgetResponse>(
      `/organizations/${organizationId}/budget`,
      payload
    );

    return response.data;
  },

};