import { expect, test } from "@playwright/test";

function buildMinimalPdfBuffer(text: string): Buffer {
  const safe = text.replace(/[()\\]/g, "");
  const stream = `BT /F1 12 Tf 72 720 Td (${safe}) Tj ET`;
  const objs = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
    `4 0 obj << /Length ${stream.length} >> stream\n${stream}\nendstream endobj\n`,
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [];
  for (const o of objs) {
    offsets.push(Buffer.byteLength(pdf, "utf8"));
    pdf += o;
  }
  const xrefStart = Buffer.byteLength(pdf, "utf8");
  pdf += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  for (const off of offsets) {
    pdf += `${String(off).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer << /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xrefStart}\n%%EOF\n`;
  return Buffer.from(pdf, "utf8");
}

test("full end-to-end flow: auth, partial estimate, chat, quotation PDF, reports, companies, benchmarks", async ({
  page,
  browser,
}) => {
  test.setTimeout(120_000);
  const unique = Date.now();
  const email = `e2e_${unique}@example.com`;
  const password = "StrongPassword123!";
  const orgName = `E2E Org ${unique}`;

  // 1. Register
  await page.goto("/register");
  await page.locator("#fullName").fill("E2E Tester");
  await page.locator("#organizationName").fill(orgName);
  await page.locator("#country").fill("India");
  await page.locator("#city").fill("Bengaluru");
  await page.locator("#email").fill(email);
  await page.locator("#password").fill(password);
  await page.getByRole("button", { name: "Create workspace" }).click();
  await page.waitForURL("**/dashboard", { timeout: 100_000, waitUntil: "domcontentloaded" });
  await page.close();

  // 2. Fresh context Login
  const ctx = await browser.newContext({ acceptDownloads: true });
  const p = await ctx.newPage();
  await p.goto("/login");
  await p.locator("#email").fill(email);
  await p.locator("#password").fill(password);
  await p.getByRole("button", { name: "Sign in" }).click();
  await p.waitForURL("**/dashboard", { timeout: 100_000, waitUntil: "domcontentloaded" });

  // 3a. Create Partial Estimate (Europe / USD -> missing roles -> Partial Estimate warning + Unavailable)
  await p.goto("/projects/new");
  await p.locator("#projectName").fill(`Europe Partial ${unique}`);
  await p.locator("#region").selectOption("Europe");
  await p.locator("#currency").selectOption("USD");
  await p.getByRole("button", { name: "Calculate Deterministic Estimate" }).click();
  await p.waitForURL("**/estimates/**", { timeout: 25_000 });
  await expect(p.getByText(/partial/i).first()).toBeVisible();
  await expect(p.getByText(/PARTIAL ESTIMATE/i).first()).toBeVisible();
  await expect(p.getByText("Unavailable").first()).toBeVisible();
  await expect(p.getByText(/ratios:\s*assumption/i)).toBeVisible();

  // 3b. Create India Bengaluru Estimate (for chat, quotation & reports)
  await p.goto("/projects/new");
  await p.locator("#projectName").fill(`India Build ${unique}`);
  await p.locator("#region").selectOption("India");
  await p.locator("#city").selectOption("Bengaluru");
  await p.locator("#currency").selectOption("INR");
  await p.getByRole("button", { name: "Calculate Deterministic Estimate" }).click();
  await p.waitForURL("**/estimates/**", { timeout: 25_000 });
  await expect(p.getByText("Expected / Fair Market")).toBeVisible();
  const expectedScenario = p.getByText("Expected / Fair Market Scenario", { exact: true });
  const expectedTotalText =
    (await expectedScenario.locator("xpath=../h3").textContent()) || "";
  const expectedAmount = Number(expectedTotalText.replace(/[^\d.]/g, ""));
  expect(Number.isFinite(expectedAmount)).toBe(true);
  expect(expectedAmount).toBeGreaterThan(0);

  // Extract projectId from Saved Projects (a[href$="/scope"] has /projects/<UUID>/scope)
  await p.goto("/projects");
  const scopeLink = p.locator('a[href$="/scope"]').first();
  await expect(scopeLink).toBeVisible({ timeout: 15_000 });
  const href = await scopeLink.getAttribute("href");
  const match = href?.match(/\/projects\/([^/]+)\/scope/);
  expect(match).toBeTruthy();
  const projectId = match![1];

  // 4. Chat question -> deterministic estimate numbers
  await p.goto("/chat");
  await p.locator("select").first().selectOption(projectId);
  await p.getByRole("button", { name: /New Chat/i }).click();
  await p.getByPlaceholder("Ask about project cost, scope, companies, or uploaded quotations...").fill(
    "What is the estimated cost of this project?"
  );
  await p.getByRole("button", { name: /Send/i }).click();
  await expect(p.getByText(/Expected \/ Fair Market Cost:/i).first()).toBeVisible({
    timeout: 25_000,
  });
  const chatResponse =
    (await p.getByText(/Expected \/ Fair Market Cost:/i).first().textContent()) || "";
  const chatExpectedCost = chatResponse.match(
    /Expected \/ Fair Market Cost:\s*INR\s*([\d,]+(?:\.\d+)?)/i
  );
  expect(chatExpectedCost).not.toBeNull();
  expect(Math.round(Number(chatExpectedCost![1].replace(/,/g, "")))).toBe(
    Math.round(expectedAmount)
  );

  // 5. Upload Quotation PDF -> Analysis Page
  await p.goto(`/projects/${projectId}/quotations/upload`);
  const pdfBuf = buildMinimalPdfBuffer("Vendor: Alpha Quote\nTotal Quoted Amount: INR 1500000\nTimeline: 12 weeks");
  await p.locator('input[type="file"]').setInputFiles({
    name: "vendor_quote.pdf",
    mimeType: "application/pdf",
    buffer: pdfBuf,
  });
  await p.getByRole("button", { name: "Upload and review" }).click();
  await p.waitForURL(
    (url) =>
      new RegExp(`/projects/${projectId}/quotations/[^/]+$`).test(url.pathname) &&
      !url.pathname.endsWith("/upload"),
    { timeout: 25_000 }
  );
  await expect(p.getByRole("textbox", { name: "Vendor name" })).toHaveValue(/Alpha Quote/i, {
    timeout: 15_000,
  });

  // 6. Reports -> Generate & Download PDF + Excel
  await p.goto(`/projects/${projectId}/reports`);
  await p.getByRole("button", { name: "Generate PDF" }).first().click();
  await expect(p.getByRole("button", { name: "Download" }).first()).toBeVisible({ timeout: 20_000 });
  const [pdfDl] = await Promise.all([
    p.waitForEvent("download"),
    p.getByRole("button", { name: "Download" }).first().click(),
  ]);
  expect(pdfDl.suggestedFilename()).toContain(".pdf");

  await p.getByRole("button", { name: "Generate Excel" }).click();
  await expect(p.getByRole("button", { name: "Download" }).nth(1)).toBeVisible({ timeout: 20_000 });
  const [xlsxDl] = await Promise.all([
    p.waitForEvent("download"),
    p.getByRole("button", { name: "Download" }).first().click(),
  ]);
  expect(xlsxDl.suggestedFilename()).toMatch(/\.(xlsx|excel)$/i);

  // 7. Companies page -> DEMO label
  await p.goto("/companies");
  await expect(p.getByText("DEMO COMPANY").first()).toBeVisible({ timeout: 15_000 });

  // 8. Benchmarks page -> unverified badge on LLM API Pricing
  await p.goto("/benchmarks");
  await expect(p.getByText("LLM API Pricing")).toBeVisible({ timeout: 15_000 });
  await expect(p.getByText(/unverified/i).first()).toBeVisible({ timeout: 15_000 });

  await ctx.close();
});
