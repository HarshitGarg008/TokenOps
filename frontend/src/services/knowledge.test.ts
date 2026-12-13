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

import {
  knowledgeService,
} from "@/services/knowledge";

describe("Knowledge API service", () => {
  it("queries the organization knowledge base", async () => {
    const response =
      await knowledgeService.queryKnowledge(
        "org-a",
        {
          question: "What is our budget?",
          model: "smart-model",
          top_k: 5,
        }
      );

    expect(response.answer)
      .toContain("$500");

    expect(response.sources).toHaveLength(1);

    expect(response.cited_source_ids)
      .toContain("S1");
  });

  it("lists organization documents", async () => {
    const response =
      await knowledgeService.listDocuments(
        "org-a"
      );

    expect(response).toEqual([]);
  });

  it("handles forbidden organization access", async () => {
    await expect(
      knowledgeService.queryKnowledge(
        "org-b",
        {
          question: "Read private documents",
          top_k: 5,
        }
      )
    ).rejects.toMatchObject({
      response: {
        status: 403,
      },
    });
  });

  it("handles invalid Top K", async () => {
    await expect(
      knowledgeService.queryKnowledge(
        "org-a",
        {
          question: "Explain the policy",
          top_k: 100,
        }
      )
    ).rejects.toMatchObject({
      response: {
        status: 422,
      },
    });
  });

  it.each([
    402,
    429,
    502,
    503,
  ])("propagates HTTP %s errors", async (status) => {
    server.use(
      http.post(
        "*/api/v1/organizations/:organizationId/knowledge/query",
        () => HttpResponse.json(
          {
            detail: "Simulated API error",
          },
          { status }
        )
      )
    );

    await expect(
      knowledgeService.queryKnowledge(
        "org-a",
        {
          question: "Explain the policy",
          top_k: 5,
        }
      )
    ).rejects.toMatchObject({
      response: {
        status,
      },
    });
  });

  it("sends the correct request payload", async () => {
    let capturedBody: unknown;

    server.use(
      http.post(
        "*/api/v1/organizations/:organizationId/knowledge/query",
        async ({ request }) => {
          capturedBody = await request.json();

          return HttpResponse.json({
            answer: "Test answer",
          });
        }
      )
    );

    await knowledgeService.queryKnowledge(
      "org-a",
      {
        question: "Explain Redis",
        model: "fast-model",
        top_k: 7,
      }
    );

    expect(capturedBody).toEqual({
      question: "Explain Redis",
      model: "fast-model",
      top_k: 7,
    });
  });
});