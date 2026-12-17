import { defineConfig } from "@playwright/test";

const port = process.env.PLAYWRIGHT_PORT || "3001";
const baseURL = process.env.PLAYWRIGHT_BASE_URL || `http://localhost:${port}`;

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  use: {
    baseURL,
    headless: true,
  },
  webServer: process.env.PW_NO_WEBSERVER
    ? undefined
    : {
        command: `npm run build && npm run start -- --hostname localhost --port ${port} & node warmup.js`,
        url: baseURL,
        reuseExistingServer: false,
        timeout: 180_000,
        env: { 
          PLAYWRIGHT_TEST: "1",
          CORS_ORIGINS: `http://localhost:3000,http://127.0.0.1:3000,http://localhost:${port}`,
        },
      },
});
