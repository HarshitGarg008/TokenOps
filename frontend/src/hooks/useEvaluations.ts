import {
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";

import { useAuth } from "@/hooks/useAuth";
import { evaluationService } from "@/services/evaluation";

import type {
  EvaluationRunRequest,
} from "@/types/evaluation";

export function useEvaluationAccess() {
  const { organization } = useAuth();

  const organizationId = organization?.id ?? "";

  const hasAccess =
    !!organizationId &&
    (
      organization?.role === "owner" ||
      organization?.role === "admin"
    );

  return {
    organizationId,
    hasAccess,
  };
}

export const evaluationKeys = {
  all: (organizationId: string) =>
    ["evaluations", organizationId] as const,

  list: (
    organizationId: string,
    page: number,
    pageSize: number
  ) =>
    [
      "evaluations",
      organizationId,
      "list",
      page,
      pageSize,
    ] as const,

  detail: (
    organizationId: string,
    runId: string
  ) =>
    [
      "evaluations",
      organizationId,
      "detail",
      runId,
    ] as const,
};

export function useEvaluationHistory(
  page = 1,
  pageSize = 20
) {
  const {
    organizationId,
    hasAccess,
  } = useEvaluationAccess();

  return useQuery({
    queryKey: evaluationKeys.list(
      organizationId,
      page,
      pageSize
    ),

    queryFn: () =>
      evaluationService.list(
        organizationId,
        page,
        pageSize
      ),

    enabled: hasAccess,
    staleTime: 15000,
  });
}

export function useEvaluationRun(runId: string) {
  const {
    organizationId,
    hasAccess,
  } = useEvaluationAccess();

  return useQuery({
    queryKey: evaluationKeys.detail(
      organizationId,
      runId
    ),

    queryFn: () =>
      evaluationService.get(
        organizationId,
        runId
      ),

    enabled: hasAccess && !!runId,
  });
}

export function useRunEvaluation() {
  const { organizationId } = useEvaluationAccess();

  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (payload: EvaluationRunRequest) =>
      evaluationService.run(
        organizationId,
        payload
      ),

    retry: false,

    onSuccess: async (run) => {
      queryClient.setQueryData(
        evaluationKeys.detail(
          run.organization_id,
          run.id
        ),
        run
      );

      await queryClient.invalidateQueries({
        queryKey: evaluationKeys.all(
          run.organization_id
        ),
      });
    },
  });
}