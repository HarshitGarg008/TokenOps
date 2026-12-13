import {
  describe,
  expect,
  it,
} from "vitest";

import {
  renderHook,
  act,
} from "@testing-library/react";

import {
  useSessionStorage,
  clearTokenOpsConfiguration,
} from "@/hooks/useSessionStorage";

describe("useSessionStorage", () => {
  it("uses the default value", () => {
    const { result } = renderHook(() =>
      useSessionStorage("model", "auto")
    );

    expect(result.current[0]).toBe("auto");
  });

  it("loads an existing value", () => {
    sessionStorage.setItem(
      "model",
      JSON.stringify("fast-model")
    );

    const { result } = renderHook(() =>
      useSessionStorage("model", "auto")
    );

    expect(result.current[0]).toBe("fast-model");
  });

  it("persists updated values", () => {
    const { result } = renderHook(() =>
      useSessionStorage("temperature", 0.7)
    );

    act(() => {
      result.current[1](0);
    });

    expect(
      sessionStorage.getItem("temperature")
    ).toBe("0");
  });

  it("restores configuration after remounting", () => {
    const first = renderHook(() =>
      useSessionStorage("topK", 5)
    );

    act(() => {
      first.result.current[1](8);
    });

    first.unmount();

    const second = renderHook(() =>
      useSessionStorage("topK", 5)
    );

    expect(second.result.current[0]).toBe(8);
  });

  it("supports functional state updates", () => {
    const { result } = renderHook(() =>
      useSessionStorage("topK", 5)
    );

    act(() => {
      result.current[1]((previous) => previous + 1);
    });

    expect(result.current[0]).toBe(6);
  });

  it("handles malformed JSON", () => {
    sessionStorage.setItem("model", "{invalid");

    const { result } = renderHook(() =>
      useSessionStorage("model", "default")
    );

    expect(result.current[0]).toBe("default");
  });

  it("preserves zero instead of using the default", () => {
    sessionStorage.setItem("temperature", "0");

    const { result } = renderHook(() =>
      useSessionStorage("temperature", 0.7)
    );

    expect(result.current[0]).toBe(0);
  });

  it("isolates organization configurations", () => {
    const first = renderHook(() =>
      useSessionStorage(
        "tokenops:playground:org-a:model",
        "auto"
      )
    );

    act(() => {
      first.result.current[1]("fast-model");
    });

    first.unmount();

    const second = renderHook(() =>
      useSessionStorage(
        "tokenops:playground:org-b:model",
        "auto"
      )
    );

    expect(second.result.current[0]).toBe("auto");

    second.unmount();

    const restored = renderHook(() =>
      useSessionStorage(
        "tokenops:playground:org-a:model",
        "auto"
      )
    );

    expect(restored.result.current[0])
      .toBe("fast-model");
  });

  it("isolates Playground and Knowledge Assistant", () => {
    sessionStorage.setItem(
      "tokenops:playground:org-a:model",
      JSON.stringify("fast-model")
    );

    const { result } = renderHook(() =>
      useSessionStorage(
        "tokenops:knowledge-assistant:org-a:model",
        "default"
      )
    );

    expect(result.current[0]).toBe("default");
  });
});

describe("clearTokenOpsConfiguration", () => {
  it("removes configuration during logout cleanup", () => {
    sessionStorage.setItem(
      "tokenops:playground:org-a:model",
      '"fast-model"'
    );

    sessionStorage.setItem(
      "tokenops:knowledge-assistant:org-a:topK",
      "7"
    );

    clearTokenOpsConfiguration();

    expect(
      sessionStorage.getItem(
        "tokenops:playground:org-a:model"
      )
    ).toBeNull();

    expect(
      sessionStorage.getItem(
        "tokenops:knowledge-assistant:org-a:topK"
      )
    ).toBeNull();
  });

  it("preserves unrelated storage entries", () => {
    sessionStorage.setItem("unrelated", "value");

    clearTokenOpsConfiguration();

    expect(sessionStorage.getItem("unrelated"))
      .toBe("value");
  });
});