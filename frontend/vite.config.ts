import path from "node:path";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],

  resolve: {
    alias: {
      "@": path.resolve(import.meta.dirname, "./src"),
    },
  },

  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
      },
    },
  },

  test: {
    globals: true,

    environment: "jsdom",

    environmentOptions: {
    jsdom: {
      url: "http://localhost:5173",
    },
  },

    setupFiles: ["./src/test/setup.ts"],

    include: [
      "src/**/*.test.ts",
      "src/**/*.test.tsx",
    ],

    clearMocks: true,

    coverage: {
      provider: "v8",

      reporter: ["text", "html", "json"],

      exclude: [
        "node_modules/",
        "src/test/",
        "**/*.test.ts",
        "**/*.test.tsx",
        "**/*.d.ts",
      ],
    },
  },
});