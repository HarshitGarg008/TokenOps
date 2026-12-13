import {
  beforeEach,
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

import DocumentUpload from "./DocumentUpload";

const mocks = vi.hoisted(() => ({
  mutateAsync: vi.fn(),
  success: vi.fn(),
  error: vi.fn(),
}));

vi.mock("@/hooks/useKnowledge", () => ({
  useKnowledgeAccess: () => ({
    organizationId: "org-a",
    hasAccess: true,
    isAdmin: true,
  }),

  useUploadDocument: () => ({
    mutateAsync: mocks.mutateAsync,
    isPending: false,
  }),
}));

vi.mock("sonner", () => ({
  toast: {
    success: mocks.success,
    error: mocks.error,
    info: vi.fn(),
  },
}));

function getFileInput(container: HTMLElement) {
  const input = container.querySelector(
    'input[type="file"]'
  );

  if (!(input instanceof HTMLInputElement)) {
    throw new Error("File input not found");
  }

  return input;
}

describe("DocumentUpload", () => {
  beforeEach(() => {
    mocks.mutateAsync.mockReset();
  });

  it("accepts a valid text document", async () => {
    const user = userEvent.setup();

    const { container } = render(<DocumentUpload />);

    const file = new File(
      ["Engineering budget is $500."],
      "policy.txt",
      { type: "text/plain" }
    );

    await user.upload(getFileInput(container), file);

    expect(
      screen.getByText("policy.txt")
    ).toBeInTheDocument();
  });

  it("accepts a PDF document", async () => {
    const user = userEvent.setup();

    const { container } = render(<DocumentUpload />);

    const file = new File(
      ["sample PDF content"],
      "policy.pdf",
      { type: "application/pdf" }
    );

    await user.upload(getFileInput(container), file);

    expect(
      screen.getByText("policy.pdf")
    ).toBeInTheDocument();
  });

  it("rejects unsupported file extensions", async () => {
    const user = userEvent.setup({
      applyAccept: false,
    });

    const { container } = render(<DocumentUpload />);

    const file = new File(
      ["unsupported"],
      "program.exe"
    );

    await user.upload(getFileInput(container), file);

    expect(mocks.error).toHaveBeenCalled();

    expect(mocks.mutateAsync).not.toHaveBeenCalled();
  });

  it("rejects empty documents", async () => {
    const user = userEvent.setup();

    const { container } = render(<DocumentUpload />);

    const file = new File(
      [],
      "empty.txt",
      { type: "text/plain" }
    );

    await user.upload(getFileInput(container), file);

    expect(mocks.error).toHaveBeenCalled();
  });

  it("rejects oversized documents", async () => {
    const user = userEvent.setup();

    const { container } = render(
      <DocumentUpload maxFileSizeMB={1} />
    );

    const file = new File(
      [new Uint8Array(2 * 1024 * 1024)],
      "large.txt",
      { type: "text/plain" }
    );

    await user.upload(getFileInput(container), file);

    expect(mocks.error).toHaveBeenCalled();
  });

  it("uploads a selected document", async () => {
    const user = userEvent.setup();

    mocks.mutateAsync.mockResolvedValue({
      id: "document-001",
      filename: "policy.txt",
      status: "pending",
    });

    const { container } = render(<DocumentUpload />);

    const file = new File(
      ["Engineering policy"],
      "policy.txt",
      { type: "text/plain" }
    );

    await user.upload(getFileInput(container), file);

    await user.click(
      screen.getByRole("button", {
        name: /^upload(?: document)?$/i,
      })
    );

    await waitFor(() => {
      expect(mocks.mutateAsync)
        .toHaveBeenCalledWith(file);
    });
  });

  it("handles upload failure", async () => {
    const user = userEvent.setup();

    mocks.mutateAsync.mockRejectedValue(
      new Error("Upload failed")
    );

    const { container } = render(<DocumentUpload />);

    await user.upload(
      getFileInput(container),
      new File(["content"], "policy.txt", {
        type: "text/plain",
      })
    );

    await user.click(
      screen.getByRole("button", {
        name: /^upload(?: document)?$/i,
      })
    );

    await waitFor(() => {
      expect(mocks.error).toHaveBeenCalled();
    });
  });
});