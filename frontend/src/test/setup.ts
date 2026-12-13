import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";

import {
  beforeEach,
  afterEach,
  vi,
  beforeAll,
  afterAll
} from "vitest";

import { server } from "./mocks/server";

// ==========================================
// BROWSER STORAGE MOCK
// ==========================================

function createStorageMock(): Storage {
  const storage = Object.create(null) as Storage;

  Object.defineProperties(storage, {
    length: {
      configurable: true,
      get: () => Object.keys(storage).length,
    },

    getItem: {
      configurable: true,
      value: (key: string): string | null => {
        return Object.prototype.hasOwnProperty.call(
          storage,
          key
        )
          ? String(storage[key])
          : null;
      },
    },

    setItem: {
      configurable: true,
      value: (key: string, value: string): void => {
        Object.defineProperty(storage, key, {
          value: String(value),
          configurable: true,
          enumerable: true,
          writable: true,
        });
      },
    },

    removeItem: {
      configurable: true,
      value: (key: string): void => {
        delete storage[key];
      },
    },

    clear: {
      configurable: true,
      value: (): void => {
        for (const key of Object.keys(storage)) {
          delete storage[key];
        }
      },
    },

    key: {
      configurable: true,
      value: (index: number): string | null => {
        return Object.keys(storage)[index] ?? null;
      },
    },
  });

  return storage;
}

const localStorageMock = createStorageMock();
const sessionStorageMock = createStorageMock();

vi.stubGlobal("localStorage", localStorageMock);
vi.stubGlobal("sessionStorage", sessionStorageMock);

Object.defineProperty(window, "localStorage", {
  configurable: true,
  writable: true,
  value: localStorageMock,
});

Object.defineProperty(window, "sessionStorage", {
  configurable: true,
  writable: true,
  value: sessionStorageMock,
});

// ==========================================
// CLIPBOARD MOCK
// ==========================================

let clipboardText = "";

// ==========================================
// TEST ISOLATION
// ==========================================

beforeEach(() => {
  localStorageMock.clear();
  sessionStorageMock.clear();

  clipboardText = "";

  Object.defineProperty(navigator, "clipboard", {
    configurable: true,
    writable: true,

    value: {
      writeText: vi.fn(async (text: string) => {
        clipboardText = text;
      }),

      readText: vi.fn(async () => {
        return clipboardText;
      }),
    },
  });
});

afterEach(() => {
  cleanup();

  localStorageMock.clear();
  sessionStorageMock.clear();

  vi.clearAllMocks();
});

// ==========================================
// SCROLL INTO VIEW
// ==========================================

Object.defineProperty(
  HTMLElement.prototype,
  "scrollIntoView",
  {
    configurable: true,
    writable: true,
    value: vi.fn(),
  }
);

// ==========================================
// MATCH MEDIA
// ==========================================

Object.defineProperty(window, "matchMedia", {
  configurable: true,
  writable: true,

  value: vi.fn().mockImplementation(
    (query: string) => ({
      matches: false,
      media: query,
      onchange: null,

      addListener: vi.fn(),
      removeListener: vi.fn(),

      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),

      dispatchEvent: vi.fn(),
    })
  ),
});

// ==========================================
// RESIZE OBSERVER
// ==========================================

class ResizeObserverMock {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
}

vi.stubGlobal(
  "ResizeObserver",
  ResizeObserverMock
);

// ==========================================
// INTERSECTION OBSERVER
// ==========================================

class IntersectionObserverMock {
  observe = vi.fn();
  unobserve = vi.fn();
  disconnect = vi.fn();
  takeRecords = vi.fn(() => []);
}

vi.stubGlobal(
  "IntersectionObserver",
  IntersectionObserverMock
);

beforeAll(() => {
  server.listen({
    onUnhandledRequest: "error",
  });
});

afterEach(() => {
  server.resetHandlers();
});

afterAll(() => {
  server.close();
});