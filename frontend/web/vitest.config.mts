// maxWorkers: 4 runs the suite in about 3 minutes instead of 9; more workers made forked workers time out on start when the
// machine was busy (docs/PHASE_TEST_REPORT.md), 4 was steady in repeated runs and matches the 4 CPUs of a GitHub runner.
import { defineConfig } from "vitest/config";
import { fileURLToPath } from "node:url";
export default defineConfig({ resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } }, oxc: { jsx: { runtime: "automatic" } }, test: { environment: "jsdom", include: ["tests/**/*.test.ts", "tests/**/*.test.tsx"], setupFiles: ["./tests/setup.ts"], restoreMocks: true, maxWorkers: 4, testTimeout: 20000 } });
