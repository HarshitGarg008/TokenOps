import {
  describe,
  expect,
  it,
} from "vitest";

import {
  render,
  screen,
} from "@testing-library/react";

import userEvent from "@testing-library/user-event";

import RAGMetrics from "./RAGMetrics";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

describe("RAGMetrics", () => {
  it("renders the analytics header", () => {
    render(
      <RAGMetrics response={createRAGResponse()} />
    );

    expect(
      screen.getByText("Response Analytics")
    ).toBeInTheDocument();
  });

  it("starts collapsed", () => {
    render(
      <RAGMetrics response={createRAGResponse()} />
    );

    expect(
      screen.queryByText("Embedding Tokens")
    ).not.toBeInTheDocument();
  });

  it("expands response metrics", async () => {
    const user = userEvent.setup();

    render(
      <RAGMetrics response={createRAGResponse()} />
    );

    await user.click(
      screen.getByRole("button", {
        name: /response analytics/i,
      })
    );

    expect(
      screen.getByText("Embedding Tokens")
    ).toBeInTheDocument();

    expect(
      screen.getByText("Generation Tokens")
    ).toBeInTheDocument();

    expect(
      screen.getByText("Cost Breakdown")
    ).toBeInTheDocument();
  });

  it("shows the cache hit badge", () => {
    render(
      <RAGMetrics
        response={createRAGResponse({
          cache_hit: true,
        })}
      />
    );

    expect(
      screen.getByText("Cache Hit")
    ).toBeInTheDocument();
  });

  it("does not show a hit badge on a miss", () => {
    render(
      <RAGMetrics
        response={createRAGResponse({
          cache_hit: false,
        })}
      />
    );

    expect(
      screen.queryByText("Cache Hit")
    ).not.toBeInTheDocument();
  });

  it("handles unknown pricing", async () => {
    const user = userEvent.setup();

    render(
      <RAGMetrics
        response={createRAGResponse({
          total_cost_usd: null,
        })}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /response analytics/i,
      })
    );

    expect(
      screen.getByText(
        /complete pricing information is unavailable/i
      )
    ).toBeInTheDocument();
  });

  it("handles missing token counts without NaN", async () => {
    const user = userEvent.setup();

    const { container } = render(
      <RAGMetrics
        response={createRAGResponse({
          embedding_tokens: undefined,
          generation_tokens: undefined,
        })}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /response analytics/i,
      })
    );

    expect(container.textContent).not.toContain("NaN");
  });

  it("copies the request ID", async () => {
    const user = userEvent.setup();

    render(
      <RAGMetrics response={createRAGResponse()} />
    );

    await user.click(
      screen.getByRole("button", {
        name: /response analytics/i,
      })
    );

    await user.click(
      screen.getByRole("button", {
        name: /copy request id/i,
      })
    );

    expect(
      await navigator.clipboard.readText()
    ).toBe("test-request-001");
  });
});