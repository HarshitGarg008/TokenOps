import { http, HttpResponse } from "msw";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

export const handlers = [
  http.post(
    "*/api/v1/organizations/:organizationId/knowledge/query",
    async ({ params, request }) => {
      if (params.organizationId !== "org-a") {
        return HttpResponse.json(
          {
            detail: "Access denied",
          },
          { status: 403 }
        );
      }

      const body = await request.json() as {
        question: string;
        model?: string | null;
        top_k?: number;
      };

      if (
        !body.question?.trim() ||
        body.question.length > 2000
      ) {
        return HttpResponse.json(
          {
            detail: "Invalid question",
          },
          { status: 422 }
        );
      }

      if (
        body.top_k !== undefined &&
        (body.top_k < 1 || body.top_k > 10)
      ) {
        return HttpResponse.json(
          {
            detail: "Invalid top_k",
          },
          { status: 422 }
        );
      }

      return HttpResponse.json(
        createRAGResponse({
          question: body.question,
          requested_model: body.model ?? null,
        })
      );
    }
  ),

  http.get(
    "*/api/v1/organizations/:organizationId/knowledge/documents",
    ({ params }) => {
      if (params.organizationId !== "org-a") {
        return HttpResponse.json(
          { detail: "Access denied" },
          { status: 403 }
        );
      }

      return HttpResponse.json([]);
    }
  ),
];