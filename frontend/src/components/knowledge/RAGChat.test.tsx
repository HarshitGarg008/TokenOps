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

import {
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";

import RAGChat from "./RAGChat";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

const mocks = vi.hoisted(() => ({
  query: vi.fn(),
  reset: vi.fn(),
  isAdmin: true,
  organizationId: "org-a",
  isPending: false,
}));

vi.mock("@/hooks/useKnowledge", () => ({
  useKnowledgeAccess: () => ({
    organizationId: mocks.organizationId,
    hasAccess: true,
    isAdmin: mocks.isAdmin,
  }),

  useQueryKnowledge: () => ({
    mutateAsync: mocks.query,
    reset: mocks.reset,
    isPending: mocks.isPending,
  }),
}));

function renderChat() {
  const client = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
      },
      mutations: {
        retry: false,
      },
    },
  });

  return render(
    <QueryClientProvider client={client}>
      <RAGChat key={mocks.organizationId} />
    </QueryClientProvider>
  );
}

describe("RAGChat", () => {
  beforeEach(() => {
    mocks.query.mockReset();
    mocks.reset.mockReset();

    mocks.isAdmin = true;
    mocks.organizationId = "org-a";
    mocks.isPending = false;

    mocks.query.mockResolvedValue(
      createRAGResponse()
    );
  });

  it("renders the Knowledge Assistant", () => {
    renderChat();

    expect(
      screen.getByRole("heading", {
        name: "Knowledge Assistant",
      })
    ).toBeInTheDocument();
  });

  it("disables submission for empty questions", () => {
    renderChat();

    expect(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    ).toBeDisabled();
  });

  it("submits questions with default configuration", async () => {
    const user = userEvent.setup();

    renderChat();

    await user.type(
      screen.getByRole("textbox", {
        name: /knowledge base question/i,
      }),
      "What is our monthly AI budget?"
    );

    await user.click(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    );

    await waitFor(() => {
      expect(mocks.query).toHaveBeenCalledWith({
        question: "What is our monthly AI budget?",
        model: null,
        top_k: 5,
      });
    });
  });

  it("uses the selected generation model", async () => {
    const user = userEvent.setup();

    renderChat();

    await user.selectOptions(
      screen.getByLabelText("Generation Model"),
      "smart-model"
    );

    await user.type(
      screen.getByRole("textbox", {
        name: /knowledge base question/i,
      }),
      "Explain the policy"
    );

    await user.click(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    );

    await waitFor(() => {
      expect(mocks.query).toHaveBeenCalledWith({
        question: "Explain the policy",
        model: "smart-model",
        top_k: 5,
      });
    });
  });

  it("displays the generated answer", async () => {
    const user = userEvent.setup();

    renderChat();

    await user.type(
      screen.getByRole("textbox", {
        name: /knowledge base question/i,
      }),
      "What is our budget?"
    );

    await user.click(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    );

    expect(
      await screen.findByText(
        /the monthly AI budget is \$500/i
      )
    ).toBeInTheDocument();
  });

  it("handles failed queries", async () => {
    const user = userEvent.setup();

    mocks.query.mockRejectedValue(
      new Error("Provider unavailable")
    );

    renderChat();

    await user.type(
      screen.getByRole("textbox", {
        name: /knowledge base question/i,
      }),
      "Explain the policy"
    );

    await user.click(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    );

    expect(
      await screen.findByText(
        /an unexpected error occurred/i
      )
    ).toBeInTheDocument();
  });

  it("blocks unauthorized members", () => {
    mocks.isAdmin = false;

    renderChat();

    expect(
      screen.getByText(
        "Administrator access required"
      )
    ).toBeInTheDocument();

    expect(
      screen.queryByRole("button", {
        name: /^send$/i,
      })
    ).not.toBeInTheDocument();
  });

  it("disables submission while loading", () => {
    mocks.isPending = true;

    renderChat();

    expect(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    ).toBeDisabled();
  });

  it("restores saved configuration", () => {
    sessionStorage.setItem(
      "tokenops:knowledge-assistant:org-a:model",
      JSON.stringify("smart-model")
    );

    sessionStorage.setItem(
      "tokenops:knowledge-assistant:org-a:topK",
      "8"
    );

    renderChat();

    expect(
      screen.getByLabelText("Generation Model")
    ).toHaveValue("smart-model");

    expect(
      screen.getByRole("slider")
    ).toHaveValue("8");
  });

  it("resets configuration to defaults", async () => {
    const user = userEvent.setup();

    sessionStorage.setItem(
      "tokenops:knowledge-assistant:org-a:topK",
      "8"
    );

    renderChat();

    await user.selectOptions(
      screen.getByLabelText("Generation Model"),
      "gemini-model"
    );

    await user.click(
      screen.getByRole("button", {
        name: /reset configuration/i,
      })
    );

    expect(
      screen.getByLabelText("Generation Model")
    ).toHaveValue("default");

    expect(
      screen.getByRole("slider")
    ).toHaveValue("5");
  });

  it("isolates organization configuration", () => {
    sessionStorage.setItem(
      "tokenops:knowledge-assistant:org-a:model",
      JSON.stringify("smart-model")
    );

    mocks.organizationId = "org-b";

    renderChat();

    expect(
      screen.getByLabelText("Generation Model")
    ).toHaveValue("default");
  });

  it("clears conversation without resetting configuration", async () => {
    const user = userEvent.setup();

    renderChat();

    await user.selectOptions(
      screen.getByLabelText("Generation Model"),
      "smart-model"
    );

    await user.type(
      screen.getByRole("textbox", {
        name: /knowledge base question/i,
      }),
      "What is our budget?"
    );

    await user.click(
      screen.getByRole("button", {
        name: /^send$/i,
      })
    );

    await screen.findByText(
      /the monthly AI budget is \$500/i
    );

    await user.click(
      screen.getByRole("button", {
        name: /clear chat/i,
      })
    );

    expect(
      screen.queryByText(
        /the monthly AI budget is \$500/i
      )
    ).not.toBeInTheDocument();

    expect(
      screen.getByLabelText("Generation Model")
    ).toHaveValue("smart-model");
  });
});