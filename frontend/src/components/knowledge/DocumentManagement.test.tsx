import {
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  render,
  screen,
  waitFor,
} from "@testing-library/react";

import userEvent from "@testing-library/user-event";

import DocumentStatus from "./DocumentStatus";
import EmbeddingButton from "./EmbeddingButton";

import type { DocumentResponse } from "@/types/knowledge";

const mocks = vi.hoisted(() => ({
  embed: vi.fn(),
  isAdmin: true,
  isPending: false,
}));

vi.mock("@/hooks/useKnowledge", () => ({
  useKnowledgeAccess: () => ({
    organizationId: "org-a",
    hasAccess: true,
    isAdmin: mocks.isAdmin,
  }),

  useEmbedDocument: () => ({
    mutateAsync: mocks.embed,
    isPending: mocks.isPending,
  }),
}));

function createDocument(
  status: DocumentResponse["status"] = "pending"
): DocumentResponse {
  return {
    id: "document-001",
    organization_id: "org-a",
    uploaded_by: null,
    filename: "policy.txt",
    content_type: "text/plain",
    file_size_bytes: 1024,
    status,
    chunk_count: 3,
    error_message: null,
    created_at: "2026-12-13T10:00:00Z",
    updated_at: "2026-12-13T10:00:00Z",
  };
}

describe("DocumentStatus", () => {
  it.each([
    "pending",
    "processing",
    "ready",
    "failed",
  ] as const)("renders %s status", (status) => {
    render(<DocumentStatus status={status} />);

    expect(
      screen.getByText(new RegExp(status, "i"))
    ).toBeInTheDocument();
  });
});

describe("EmbeddingButton", () => {
  it("allows embedding pending documents", async () => {
    const user = userEvent.setup();

    mocks.isAdmin = true;
    mocks.isPending = false;

    mocks.embed.mockResolvedValue(
      createDocument("ready")
    );

    render(
      <EmbeddingButton
        document={createDocument("pending")}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /generate embeddings/i,
      })
    );

    await waitFor(() => {
      expect(mocks.embed)
        .toHaveBeenCalledWith("document-001");
    });
  });

  it("allows retrying failed documents", () => {
    mocks.isAdmin = true;

    render(
      <EmbeddingButton
        document={createDocument("failed")}
      />
    );

    expect(
      screen.getByRole("button", {
        name: /retry/i,
      })
    ).toBeInTheDocument();
  });

  it("disables processing documents", () => {
    mocks.isAdmin = true;

    render(
      <EmbeddingButton
        document={createDocument("processing")}
      />
    );

    expect(
      screen.getByRole("button")
    ).toBeDisabled();
  });

  it("shows indexed status for ready documents", () => {
    mocks.isAdmin = true;

    render(
      <EmbeddingButton
        document={createDocument("ready")}
      />
    );

    expect(
      screen.getByText(/indexed/i)
    ).toBeInTheDocument();
  });

  it("hides embedding controls from members", () => {
    mocks.isAdmin = false;

    render(
      <EmbeddingButton
        document={createDocument("pending")}
      />
    );

    expect(
      screen.queryByRole("button")
    ).not.toBeInTheDocument();

    mocks.isAdmin = true;
  });
});