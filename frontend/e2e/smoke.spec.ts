import { expect, test } from "@playwright/test";

test("register, login, create project, and view deterministic estimate", async ({
  page,
  browser,
}) => {
  const unique = Date.now();
  const email = `smoke_${unique}@example.com`;
  const password = "StrongPassword123!";
  const orgName = `Smoke Org ${unique}`;
  const projectName = `Smoke RAG Build ${unique}`;

  // 1. Register
  await page.goto("/register");
  await page.locator("#fullName").fill("Smoke Tester");
  await page.locator("#organizationName").fill(orgName);
  await page.locator("#country").fill("India");
  await page.locator("#city").fill("Bengaluru");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Create workspace" }).click();
  await page.waitForURL("**/dashboard", { timeout: 100_000, waitUntil: "domcontentloaded" });
  await page.close();

  // 2. Fresh context -> Login
  const context2 = await browser.newContext();
  const page2 = await context2.newPage();
  await page2.goto("/login");
  await page2.waitForSelector("#email", { state: "visible", timeout: 30_000 });
  await page2.waitForSelector("#password", { state: "visible", timeout: 10_000 });
  await page2.locator("#email").fill(email);
  await page2.locator("#password").fill(password);
  await page2.getByRole("button", { name: "Sign in" }).click();
  await page2.waitForURL("**/dashboard", { timeout: 60_000, waitUntil: "domcontentloaded" });

  // 3. Create project & deterministic estimate
  await page2.goto("/projects/new");
  await page2.waitForSelector("#projectName", { state: "visible", timeout: 30_000 });
  await page2.waitForSelector("#objective", { state: "visible", timeout: 10_000 });
  await page2.locator("#projectName").fill(projectName);
  await page2.locator("#objective").fill("Automate customer support triage");
  await page2.getByRole("button", { name: "Calculate Deterministic Estimate" }).click();

  // 4. View estimate results
  await page2.waitForURL("**/estimates/**", { timeout: 60_000, waitUntil: "domcontentloaded" });
  await expect(page2.getByRole("heading", { name: "Deterministic Cost Estimate" })).toBeVisible({ timeout: 10_000 });
  await expect(page2.getByText("Expected / Fair Market")).toBeVisible({ timeout: 10_000 });
  await expect(page2.getByText("DEMO - UNVERIFIED Rates Notice")).toBeVisible({ timeout: 10_000 });
  await context2.close();
});
