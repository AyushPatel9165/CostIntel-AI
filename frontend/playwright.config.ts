import { defineConfig } from "@playwright/test";

const port = process.env.PLAYWRIGHT_PORT || "3001";
const baseURL = process.env.PLAYWRIGHT_BASE_URL || `http://127.0.0.1:${port}`;

export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  use: {
    baseURL,
    headless: true,
  },
  webServer: process.env.PW_NO_WEBSERVER
    ? undefined
    : {
        command: `npm run build && npm run start -- --hostname 127.0.0.1 --port ${port}`,
        url: baseURL,
        reuseExistingServer: false,
        timeout: 120_000,
        env: { PLAYWRIGHT_TEST: "1" },
      },
});
