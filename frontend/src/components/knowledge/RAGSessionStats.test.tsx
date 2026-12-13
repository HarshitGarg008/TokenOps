import { describe, expect, it } from "vitest";

import {
  render,
  screen,
} from "@testing-library/react";

import RAGSessionStats from "./RAGSessionStats";

import type { RAGChatMessage } from "./RAGMessage";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

describe("RAGSessionStats", () => {
  it("renders an empty session", () => {
    render(<RAGSessionStats messages={[]} />);

    expect(
      screen.getByText("Successful Queries")
    ).toBeInTheDocument();
  });

  it("aggregates successful assistant responses", () => {
    const response = createRAGResponse({
      embedding_tokens: 50,
      generation_tokens: 150,
    });

    const messages: RAGChatMessage[] = [
      {
        id: "1",
        role: "user",
        content: response.question,
        timestamp: new Date().toISOString(),
      },
      {
        id: "2",
        role: "assistant",
        content: response.answer,
        timestamp: new Date().toISOString(),
        response,
      },
    ];

    render(
      <RAGSessionStats messages={messages} />
    );

    expect(
      screen.getByText("200")
    ).toBeInTheDocument();
  });

  it("excludes failed assistant responses", () => {
    const messages: RAGChatMessage[] = [
      {
        id: "1",
        role: "assistant",
        content: "Provider unavailable",
        timestamp: new Date().toISOString(),
        isError: true,
        response: createRAGResponse({
          embedding_tokens: 100,
          generation_tokens: 999,
        }),
      },
    ];

    render(
      <RAGSessionStats messages={messages} />
    );

    expect(
      screen.queryByText("1,099")
    ).not.toBeInTheDocument();
  });

  it("clears statistics when conversation resets", () => {
    const response = createRAGResponse({
      embedding_tokens: 50,
      generation_tokens: 150,
    });

    const messages: RAGChatMessage[] = [
      {
        id: "1",
        role: "assistant",
        content: response.answer,
        timestamp: new Date().toISOString(),
        response,
      },
    ];

    const { rerender } = render(
      <RAGSessionStats messages={messages} />
    );

    expect(
      screen.getByText("200")
    ).toBeInTheDocument();

    rerender(<RAGSessionStats messages={[]} />);

    expect(
      screen.queryByText("200")
    ).not.toBeInTheDocument();
  });
});