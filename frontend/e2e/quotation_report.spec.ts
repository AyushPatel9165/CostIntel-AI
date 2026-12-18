import { expect, test } from "@playwright/test";
import path from "path";

const SYNTHETIC_QUOTE_PDF = path.resolve(
  __dirname,
  "../../backend/tests/fixtures/synthetic_test_quote.pdf"
);

test("quotation upload (synthetic PDF), comparison findings, and PDF + Excel report download", async ({
  browser,
}) => {
  test.setTimeout(120_000);
  const unique = Date.now();
  const email = `qr_${unique}@example.com`;
  const password = "StrongPassword123!";
  const orgName = `QR Org ${unique}`;

  const ctx = await browser.newContext({ acceptDownloads: true });
  const page = await ctx.newPage();

  // 1. Register workspace
  await page.goto("/register");
  await page.locator("#fullName").fill("QR Tester");
  await page.locator("#organizationName").fill(orgName);
  await page.locator("#country").fill("India");
  await page.locator("#city").fill("Bengaluru");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Create workspace" }).click();
  await page.waitForURL("**/dashboard", { timeout: 100_000, waitUntil: "domcontentloaded" });

  // 2. Create deterministic estimate
  await page.goto("/projects/new");
  await page.locator("#projectName").fill(`QR Support Build ${unique}`);
  await page.locator("#region").selectOption("India");
  await page.locator("#city").selectOption("Bengaluru");
  await page.locator("#currency").selectOption("INR");
  await page.getByRole("button", { name: "Calculate Deterministic Estimate" }).click();
  await page.waitForURL("**/estimates/**", { timeout: 25_000 });

  // Extract projectId from Saved Projects
  await page.goto("/projects");
  const scopeLink = page.locator('a[href$="/scope"]').first();
  await expect(scopeLink).toBeVisible({ timeout: 15_000 });
  const href = await scopeLink.getAttribute("href");
  const match = href?.match(/\/projects\/([^/]+)\/scope/);
  expect(match).toBeTruthy();
  const projectId = match![1];

  // 3. Upload synthetic PDF quotation (without LLM consent)
  await page.goto(`/projects/${projectId}/quotations/upload`);
  await page.locator('input[type="file"]').setInputFiles(SYNTHETIC_QUOTE_PDF);
  await page.getByRole("button", { name: "Upload and review" }).click();
  await page.waitForURL(
    (url) =>
      new RegExp(`/projects/${projectId}/quotations/[^/]+$`).test(url.pathname) &&
      !url.pathname.endsWith("/upload"),
    { timeout: 25_000 }
  );
  await expect(page.getByRole("textbox", { name: "Vendor name" })).toHaveValue(
    /SYNTHETIC TEST QUOTE/i,
    { timeout: 15_000 }
  );
  await expect(page.getByRole("spinbutton", { name: "Quoted amount" })).toHaveValue("150000.00");
  await expect(page.getByRole("spinbutton", { name: "Recurring charges" })).toHaveValue("35000.00");
  await page.getByRole("button", { name: "Compare with estimate" }).click();
  await expect(page.getByText(/Recurring charges detected/i).first()).toBeVisible({
    timeout: 15_000,
  });

  // 4. Generate & download PDF and Excel reports
  await page.goto(`/projects/${projectId}/reports`);
  await page.getByRole("button", { name: "Generate PDF" }).first().click();
  await expect(page.getByRole("button", { name: "Download" }).first()).toBeVisible({
    timeout: 20_000,
  });
  const [pdfDl] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download" }).first().click(),
  ]);
  expect(pdfDl.suggestedFilename()).toContain(".pdf");

  await page.getByRole("button", { name: "Generate Excel" }).click();
  await expect(page.getByRole("button", { name: "Download" }).nth(1)).toBeVisible({
    timeout: 20_000,
  });
  const [xlsxDl] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download" }).first().click(),
  ]);
  expect(xlsxDl.suggestedFilename()).toMatch(/\.(xlsx|excel)$/i);

  await ctx.close();
});
