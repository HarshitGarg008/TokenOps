import {
  describe,
  expect,
  it,
} from "vitest";

import {
  http,
  HttpResponse,
} from "msw";

import { server } from "@/test/mocks/server";
import { evaluationService } from "@/services/evaluation";

const ORGANIZATION_ID = "test-org";
const RUN_ID = "test-run";

const BASE_URL =
  `/api/v1/organizations/${ORGANIZATION_ID}/evaluations`;

const summary = {
  total_cases: 5,
  passed: 5,
  failed: 0,
  errors: 0,
  pass_rate: 1,
  average_latency_ms: 1,
  total_tokens: 0,
  known_cost_usd: 0,
  unknown_cost_cases: 0,
  average_scores: {
    guardrail_accuracy: 1,
  },
};

const run = {
  id: RUN_ID,
  organization_id: ORGANIZATION_ID,
  user_id: "test-user",
  category: "guardrail",
  model: null,
  dataset_version: "1.0",
  summary,
  results: [],
  created_at: "2026-12-16T00:00:00Z",
};

describe("evaluationService", () => {
  it("executes an evaluation", async () => {
    server.use(
      http.post(
        `*${BASE_URL}/run`,
        async ({ request }) => {
          const body = await request.json();

          expect(body).toEqual({
            category: "guardrail",
            model: "fast-model",
          });

          return HttpResponse.json(run, {
            status: 201,
          });
        }
      )
    );

    const response = await evaluationService.run(
      ORGANIZATION_ID,
      {
        category: "guardrail",
        model: "fast-model",
      }
    );

    expect(response.id).toBe(RUN_ID);
    expect(response.summary.pass_rate).toBe(1);
  });

  it("loads paginated evaluation history", async () => {
    server.use(
      http.get(
        `*${BASE_URL}`,
        ({ request }) => {
          const url = new URL(request.url);

          expect(
            url.searchParams.get("page")
          ).toBe("1");

          expect(
            url.searchParams.get("page_size")
          ).toBe("10");

          return HttpResponse.json({
            items: [run],
            total: 1,
            page: 1,
            page_size: 10,
          });
        }
      )
    );

    const response = await evaluationService.list(
      ORGANIZATION_ID,
      1,
      10
    );

    expect(response.total).toBe(1);
    expect(response.items).toHaveLength(1);
  });

  it("loads individual evaluation details", async () => {
    server.use(
      http.get(
        `*${BASE_URL}/${RUN_ID}`,
        () => HttpResponse.json(run)
      )
    );

    const response = await evaluationService.get(
      ORGANIZATION_ID,
      RUN_ID
    );

    expect(response.id).toBe(RUN_ID);
  });

  it("handles an unavailable evaluation", async () => {
    server.use(
      http.get(
        `*${BASE_URL}/${RUN_ID}`,
        () =>
          HttpResponse.json(
            {
              detail: "Evaluation run not found",
            },
            {
              status: 404,
            }
          )
      )
    );

    await expect(
      evaluationService.get(
        ORGANIZATION_ID,
        RUN_ID
      )
    ).rejects.toThrow();
  });
});