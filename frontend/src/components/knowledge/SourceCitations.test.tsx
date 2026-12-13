import {
  describe,
  expect,
  it,
  vi,
} from "vitest";

import {
  render,
  screen,
} from "@testing-library/react";

import userEvent from "@testing-library/user-event";

import SourceCitations from "./SourceCitations";
import SourceCitationCard from "./SourceCitationCard";
import CitationText from "./CitationText";

import {
  createRAGResponse,
} from "@/test/fixtures/knowledge";

const response = createRAGResponse();
const source = response.sources[0]!;

describe("SourceCitationCard", () => {
  it("displays the source filename", () => {
    render(
      <SourceCitationCard
        source={source}
        isCited={true}
        isExpanded={false}
        onToggle={vi.fn()}
      />
    );

    expect(
      screen.getByText(source.filename)
    ).toBeInTheDocument();
  });

  it("hides collapsed source content", () => {
    render(
      <SourceCitationCard
        source={source}
        isCited={true}
        isExpanded={false}
        onToggle={vi.fn()}
      />
    );

    expect(
      screen.queryByText(source.content)
    ).not.toBeInTheDocument();
  });

  it("shows expanded source content", () => {
    render(
      <SourceCitationCard
        source={source}
        isCited={true}
        isExpanded={true}
        onToggle={vi.fn()}
      />
    );

    expect(
      screen.getByText(source.content)
    ).toBeInTheDocument();
  });

  it("invokes the toggle callback", async () => {
    const user = userEvent.setup();
    const onToggle = vi.fn();

    render(
      <SourceCitationCard
        source={source}
        isCited={true}
        isExpanded={false}
        onToggle={onToggle}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /engineering-policy/i,
      })
    );

    expect(onToggle).toHaveBeenCalledOnce();
  });
});

describe("SourceCitations", () => {
  it("renders retrieved sources", () => {
    render(
      <SourceCitations
        sources={response.sources}
        citedSourceIds={["S1"]}
        expandedSourceIds={[]}
        onToggleSource={vi.fn()}
        onExpandAll={vi.fn()}
        onCollapseAll={vi.fn()}
      />
    );

    expect(
      screen.getByText(source.filename)
    ).toBeInTheDocument();
  });

  it("handles empty sources", () => {
    render(
      <SourceCitations
        sources={[]}
        citedSourceIds={[]}
        expandedSourceIds={[]}
        onToggleSource={vi.fn()}
        onExpandAll={vi.fn()}
        onCollapseAll={vi.fn()}
      />
    );

    expect(
      screen.queryByText(source.filename)
    ).not.toBeInTheDocument();
  });

  it("supports expanding all sources", async () => {
    const user = userEvent.setup();
    const onExpandAll = vi.fn();

    render(
      <SourceCitations
        sources={response.sources}
        citedSourceIds={["S1"]}
        expandedSourceIds={[]}
        onToggleSource={vi.fn()}
        onExpandAll={onExpandAll}
        onCollapseAll={vi.fn()}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /expand all/i,
      })
    );

    expect(onExpandAll).toHaveBeenCalledOnce();
  });

  it("supports collapsing all sources", async () => {
    const user = userEvent.setup();
    const onCollapseAll = vi.fn();

    render(
      <SourceCitations
        sources={response.sources}
        citedSourceIds={["S1"]}
        expandedSourceIds={["S1"]}
        onToggleSource={vi.fn()}
        onExpandAll={vi.fn()}
        onCollapseAll={onCollapseAll}
      />
    );

    await user.click(
      screen.getByRole("button", {
        name: /collapse all/i,
      })
    );

    expect(onCollapseAll).toHaveBeenCalledOnce();
  });
});

describe("CitationText", () => {
  it("renders ordinary text", () => {
    render(
      <CitationText
        content="This is an ordinary answer."
        sources={[]}
        onCitationClick={vi.fn()}
      />
    );

    expect(
      screen.getByText("This is an ordinary answer.")
    ).toBeInTheDocument();
  });

  it("supports valid inline citations", async () => {
    const user = userEvent.setup();
    const onCitationClick = vi.fn();

    render(
      <CitationText
        content="The budget is $500. [S1]"
        sources={response.sources}
        onCitationClick={onCitationClick}
      />
    );

    await user.click(screen.getByRole("button"));

    expect(onCitationClick).toHaveBeenCalledWith("S1");
  });

  it("does not make unknown citations clickable", () => {
    render(
      <CitationText
        content="Unknown source. [S99]"
        sources={response.sources}
        onCitationClick={vi.fn()}
      />
    );

    expect(
      screen.queryByRole("button")
    ).not.toBeInTheDocument();
  });

  it("renders HTML as text instead of executing it", () => {
    const { container } = render(
      <CitationText
        content="<script>alert('test')</script>"
        sources={[]}
        onCitationClick={vi.fn()}
      />
    );

    expect(container.querySelector("script")).toBeNull();

    expect(container.textContent)
      .toContain("<script>");
  });
});