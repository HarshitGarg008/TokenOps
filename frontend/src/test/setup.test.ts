import {
  describe,
  expect,
  it,
} from "vitest";

describe("TokenOps testing environment", () => {
  it("runs basic assertions", () => {
    expect(2 + 2).toBe(4);
  });

  it("provides a browser DOM", () => {
    const element = document.createElement("div");

    element.textContent = "TokenOps";

    expect(element).toHaveTextContent("TokenOps");
  });

  it("supports session storage", () => {
    sessionStorage.setItem(
      "tokenops:test:model",
      "fast-model"
    );

    expect(
      sessionStorage.getItem("tokenops:test:model")
    ).toBe("fast-model");
  });

  it("isolates storage between tests", () => {
    expect(
      sessionStorage.getItem("tokenops:test:model")
    ).toBeNull();
  });

  it("supports clipboard operations", async () => {
    await navigator.clipboard.writeText(
      "tokenops-request-id"
    );

    expect(
      navigator.clipboard.writeText
    ).toHaveBeenCalledWith("tokenops-request-id");
  });

  it("supports automatic chat scrolling", () => {
    const element = document.createElement("div");

    element.scrollIntoView({
      behavior: "smooth",
    });

    expect(
      element.scrollIntoView
    ).toHaveBeenCalled();
  });

  it("supports responsive media queries", () => {
    const result = window.matchMedia(
      "(min-width: 768px)"
    );

    expect(result.matches).toBe(false);
  });
});