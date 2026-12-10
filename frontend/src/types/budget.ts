export interface BudgetUpdate {
  monthly_budget_usd: string | null;
  budget_enabled: boolean;
}

export interface BudgetResponse {
  organization_id: string;

  monthly_budget_usd: string | number | null;

  budget_enabled: boolean;

  current_spending_usd: string | number;

  remaining_budget_usd: string | number | null;

  utilization_percentage: number | null;

  warning_threshold_percentage: number;

  warning_triggered: boolean;

  budget_exhausted: boolean;

  unknown_cost_requests: number;

  period_start: string;

  period_end: string;
}