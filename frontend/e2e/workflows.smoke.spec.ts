import { expect, test, type Page, type Route } from "@playwright/test";

const projectId = "11111111-1111-4111-8111-111111111111";
const estimateId = "22222222-2222-4222-8222-222222222222";
const quotationId = "33333333-3333-4333-8333-333333333333";
const companyIds = ["44444444-4444-4444-8444-444444444444", "55555555-5555-4555-8555-555555555555"];

const user = {
  id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  organization_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  email: "smoke@example.test",
  full_name: "Smoke Tester",
  role: "owner",
  is_active: true,
  llm_consent_default: false,
  default_region: "India",
  default_city: "Bengaluru",
  default_rate_type: "agency",
  created_at: "2026-01-01T00:00:00Z",
};

const organization = {
  id: user.organization_id,
  name: "Smoke Workspace",
  slug: "smoke-workspace",
  country: "India",
  city: "Bengaluru",
  is_active: true,
  created_at: "2026-01-01T00:00:00Z",
};

async function fulfillJson(route: Route, body: unknown) {
  await route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify(body),
  });
}

async function mockAuthenticatedShell(page: Page) {
  const authRequests: string[] = [];
  await page.route("**/api/v1/auth/**", async (route) => {
    const pathname = new URL(route.request().url()).pathname;
    authRequests.push(pathname);
    if (pathname.endsWith("/auth/me")) {
      await fulfillJson(route, { user, organization, csrf_token: "smoke-csrf" });
      return;
    }
    if (pathname.endsWith("/auth/logout")) {
      await fulfillJson(route, { status: "logged_out" });
      return;
    }
    await fulfillJson(route, {
      access_token: "smoke-access-token",
      token_type: "bearer",
      csrf_token: "smoke-csrf",
      user,
      organization,
    });
  });

  await page.route("**/api/v1/dashboard/summary", async (route) => {
    await fulfillJson(route, {
      is_empty: true,
      projects_analyzed: 0,
      estimates_count: 0,
      quotations_count: 0,
      includes_demo_data: false,
      currency_totals: [],
      cost_breakdown_by_category: [],
      regional_pricing_comparison: [],
      complexity_distribution: [],
      company_comparison_activity: {
        total_companies_in_db: 0,
        demo_companies_count: 0,
        verified_companies_count: 0,
        comparison_events_count: 0,
        last_activity_at: null,
      },
      recent_estimates: [],
      recent_quotations: [],
    });
  });
  return authRequests;
}

function makeProjectRequirement() {
  return {
    id: "66666666-6666-4666-8666-666666666666",
    project_id: projectId,
    organization_id: organization.id,
    category: "Custom Software Development",
    business_objective: "Build a customer support portal",
    raw_description: "Build a customer support portal and knowledge search.",
    functional_requirements: ["Customer support portal"],
    non_functional_requirements: ["Secure access"],
    modules: ["Customer Portal"],
    user_roles: ["Admin"],
    integrations: ["PostgreSQL"],
    security_level: "standard",
    complexity_level: "medium",
    data_volume: "medium",
    performance_requirements: null,
    scalability: null,
    availability_tier: "standard",
    deployment_type: "cloud",
    maintenance_requirements: null,
    missing_fields: [],
    follow_up_questions: [],
    analyzer_provider: "deterministic",
    rate_type: "agency",
    region: "India",
    city: "Bengaluru",
    currency: "INR",
    privacy_notice: null,
    updated_at: "2026-01-01T00:00:00Z",
  };
}

function makeScopeTask(overrides: Record<string, unknown> = {}) {
  return {
    id: "77777777-7777-4777-8777-777777777777",
    title: "Build customer portal",
    role_code: "Software Engineer",
    complexity: "medium",
    estimated_hours: 24,
    risk_allowance_hours: 4,
    infrastructure_requirement: "Standard",
    dependencies: [],
    ...overrides,
  };
}

function makeScenario(
  scenario: "minimum" | "expected" | "premium",
  total: number,
  hours: number,
) {
  return {
    scenario,
    hours_factor: scenario === "minimum" ? 0.9 : scenario === "premium" ? 1.2 : 1,
    total_hours: hours,
    timeline_weeks: 4,
    development_cost: total * 0.7,
    infrastructure_setup: total * 0.05,
    software_licenses: 0,
    third_party_services: 0,
    qa_and_testing: total * 0.05,
    project_management: total * 0.05,
    deployment: total * 0.02,
    subtotal_before_contingency: total * 0.87,
    contingency: total * 0.08,
    taxable_base: total * 0.95,
    applicable_taxes: total * 0.05,
    total_project_cost: total,
    monthly_cloud: 1000,
    monthly_apis: 0,
    monthly_subscriptions: 0,
    monthly_monitoring: 0,
    monthly_support: 0,
    recurring_monthly_cost: 1000,
    annual_maintenance: 0,
    annual_cost: total + 12000,
    assumptions: ["The estimate uses the supplied WBS task hours."],
    wbs_tasks: [
      {
        title: "Scope QA",
        role_code: "Software Engineer",
        role_name: "Software Engineer",
        complexity: "high",
        base_hours: hours,
        scenario_hours: hours,
        risk_allowance_hours: 6,
        hourly_rate: 1000,
        line_cost: hours * 1000,
        rate_source: "DEMO",
        is_demo: true,
        rate_missing: false,
        infrastructure_requirement: "Standard",
        dependencies: [],
      },
    ],
  };
}

function makeEstimate() {
  return {
    id: estimateId,
    project_id: projectId,
    organization_id: organization.id,
    requirement_id: null,
    engine_version: "smoke",
    currency: "INR",
    region: "India",
    city: "Bengaluru",
    rate_type: "agency",
    confidence_level: "medium",
    data_coverage_pct: 85,
    uses_demo_rates: true,
    missing_rates_count: 0,
    warnings: ["Smoke-test estimate uses placeholder rates."],
    scenarios: {
      minimum: makeScenario("minimum", 90000, 24),
      expected: makeScenario("expected", 100000, 28),
      premium: makeScenario("premium", 120000, 34),
    },
    config_snapshot: {},
    component_sourcing: { labor: "DEMO" },
    is_partial: false,
    estimate_status: "complete",
    missing_roles: [],
    rate_type_notice: null,
    created_at: "2026-01-01T00:00:00Z",
  };
}

function makeQuotation() {
  return {
    id: quotationId,
    organization_id: organization.id,
    project_id: projectId,
    document_id: null,
    estimate_id: null,
    vendor_name: "Example Vendor",
    quoted_amount: 125000,
    currency: "INR",
    scope_summary: "Portal implementation and support",
    modules: ["Customer Portal"],
    timeline_weeks: 8,
    timeline_text: "Eight weeks",
    team_composition: "Two engineers",
    technology_stack: ["TypeScript"],
    infrastructure: "Cloud hosting",
    maintenance_terms: "Not specified",
    payment_terms: "Milestone based",
    exclusions: [],
    warranty: "Not specified",
    support_terms: "Not specified",
    recurring_charges: null,
    recurring_charges_note: "",
    extraction_provider: "local",
    llm_consent_given: false,
    status: "processed",
    comparison_summary: null,
    ocr_status: "complete",
    line_items: [],
    findings: [
      {
        id: "88888888-8888-4888-8888-888888888888",
        quotation_id: quotationId,
        finding_type: "scope_gap",
        severity: "high",
        confidence: "high",
        title: "Testing scope is unclear",
        explanation: "The submitted scope does not describe testing activities.",
        evidence: { testing_scope: "not specified" },
        suggested_question: "Can you confirm what testing is included?",
        created_at: "2026-01-01T00:00:00Z",
      },
    ],
    created_at: "2026-01-01T00:00:00Z",
    updated_at: "2026-01-01T00:00:00Z",
  };
}

function makeCompany(id: string, name: string) {
  const summary = {
    id,
    name,
    slug: name.toLowerCase().replaceAll(" ", "-"),
    official_website: null,
    country: "India",
    city: "Bengaluru",
    company_category: "Software Development",
    industry_focus: ["Technology"],
    technology_specialization: ["TypeScript", "Python"],
    public_team_size: "50-200",
    years_experience: 8,
    delivery_model: "Agile",
    support_model: "Business hours",
    public_pricing_min: null,
    public_pricing_max: null,
    public_pricing_currency: "INR",
    verification_status: "unverified",
    last_verified_at: null,
    is_demo: true,
    overall_score: 72,
    data_coverage_pct: 65,
    factor_contributions: [
      {
        factor: "Delivery experience",
        weight: 0.5,
        raw_score: 72,
        contribution: 36,
        status: "known",
        explanation: "Public experience data was returned.",
      },
      {
        factor: "Certifications",
        weight: 0.5,
        raw_score: null,
        contribution: 0,
        status: "unknown",
        explanation: "No certification data was returned.",
      },
    ],
  };
  return {
    ...summary,
    headquarters: null,
    public_partnerships: [],
    public_client_references: [],
    public_pricing_note: null,
    public_contact_email: null,
    public_contact_phone: null,
    source_urls: [],
    field_provenance: {},
    services: [],
    portfolio: [],
    reviews: [],
    certifications: [],
    updated_at: "2026-01-01T00:00:00Z",
  };
}

test("public landing, registration, and sign-in", async ({ page }) => {
  const authRequests = await mockAuthenticatedShell(page);
  await page.goto("/");

  await expect(
    page.getByRole("heading", {
      name: "Know what your software or AI project should reasonably cost.",
    }),
  ).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth),
  ).toBe(true);
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.getByRole("link", { name: "Sign in", exact: true }).first().click();
  await expect(page.getByRole("heading", { name: "Sign in" })).toBeVisible();
  await page.getByRole("link", { name: "Create one" }).click();

  await expect(page.getByRole("heading", { name: "Create workspace" })).toBeVisible();
  await page.getByLabel("Full name").fill("Smoke Tester");
  await page.getByLabel("Organization name").fill("Smoke Workspace");
  await page.getByLabel("Work email").fill(user.email);
  await page.getByLabel("Password (min 8 chars)").fill("smoke-password-123");
  await page.getByRole("button", { name: "Create workspace" }).click();
  await expect.poll(() => authRequests).toContain("/api/v1/auth/register");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByRole("heading", { name: "Organization Cost Intelligence Dashboard" })).toBeVisible();

  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page).toHaveURL(/\/login$/);
  await page.getByLabel("Work email").fill(user.email);
  await page.getByLabel("Password").fill("smoke-password-123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect.poll(() => authRequests).toContain("/api/v1/auth/login");
  await expect(page).toHaveURL(/\/dashboard$/);
  await expect(page.getByText("Smoke Workspace").first()).toBeVisible();
});

test("authenticated dashboard loads and navigation shell works", async ({ page }) => {
  await mockAuthenticatedShell(page);
  await page.route("**/api/v1/projects", async (route) => {
    await fulfillJson(route, []);
  });

  await page.goto("/dashboard");
  await expect(page.getByRole("heading", { name: "Organization Cost Intelligence Dashboard" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Main navigation" })).toBeVisible();
  const projectsLink = page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Projects" });
  await expect(projectsLink).toBeVisible();
  await expect(projectsLink).toHaveAttribute("href", "/projects");
  await expect(page.getByRole("navigation", { name: "Main navigation" }).getByRole("link", { name: "Companies" })).toBeVisible();

  await projectsLink.click();
  await expect(page).toHaveURL(/\/projects$/);
  await expect(page.getByRole("heading", { name: "Projects", exact: true })).toBeVisible();
  await expect(page.getByText("No projects yet")).toBeVisible();
});

test("project builder edits WBS and renders the estimate result", async ({ page }) => {
  await mockAuthenticatedShell(page);
  const submitted: {
    scope?: Record<string, unknown>;
    estimate?: Record<string, unknown>;
  } = {};
  const requirement = makeProjectRequirement();

  await page.route("**/api/v1/projects", async (route) => {
    if (route.request().method() === "POST") {
      await fulfillJson(route, {
        id: projectId,
        organization_id: organization.id,
        created_by_user_id: user.id,
        name: "Smoke WBS Project",
        description: "Customer support portal",
        category: requirement.category,
        target_country: "India",
        target_city: "Bengaluru",
        currency: "INR",
        status: "draft",
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:00Z",
      });
      return;
    }
    await fulfillJson(route, []);
  });
  await page.route(`**/api/v1/projects/${projectId}/analyze`, async (route) => {
    await fulfillJson(route, requirement);
  });
  await page.route(`**/api/v1/projects/${projectId}/requirements`, async (route) => {
    await fulfillJson(route, requirement);
  });
  await page.route(`**/api/v1/projects/${projectId}/scope`, async (route) => {
    if (route.request().method() === "POST") {
      submitted.scope = route.request().postDataJSON() as Record<string, unknown>;
      const tasks = (submitted.scope.tasks as Array<Record<string, unknown>> | undefined) || [
        makeScopeTask(),
      ];
      await fulfillJson(route, {
        project_id: projectId,
        modules: [{ id: "module-1", name: "Customer Portal", complexity: "medium", sort_order: 0 }],
        tasks: tasks.map((task) => makeScopeTask(task)),
        hours_source: "deterministic_wbs_engine",
      });
      return;
    }
    await fulfillJson(route, {
      project_id: projectId,
      modules: [],
      tasks: [makeScopeTask()],
      hours_source: "deterministic_wbs_engine",
    });
  });
  await page.route("**/api/v1/estimates", async (route) => {
    if (route.request().method() === "POST") {
      submitted.estimate = route.request().postDataJSON() as Record<string, unknown>;
      await fulfillJson(route, makeEstimate());
      return;
    }
    await fulfillJson(route, makeEstimate());
  });
  await page.route(`**/api/v1/estimates/${estimateId}`, async (route) => {
    await fulfillJson(route, makeEstimate());
  });

  await page.goto("/projects/builder");
  await page.getByLabel("Project Name").fill("Smoke WBS Project");
  await page.getByLabel("Project Description").fill("Build a support portal with knowledge search.");
  await page.getByRole("button", { name: "Analyze Requirements" }).click();
  await expect(page.getByRole("heading", { name: "Structured Requirements (Editable)" })).toBeVisible();
  await expect(page.getByLabel("Task title")).toHaveValue("Build customer portal");

  await page.getByLabel("Task title").fill("Scope QA");
  await page.getByLabel("Role code").fill("Quality Engineer");
  await page.getByLabel("Estimated hours").fill("32");
  await page.getByRole("button", { name: "Get Estimate" }).click();
  await expect.poll(() => submitted.scope).toBeDefined();
  await expect.poll(() => submitted.estimate).toBeDefined();

  await expect(page).toHaveURL(new RegExp(`/estimates/${estimateId}$`));
  await expect(page.getByRole("heading", { name: "Deterministic Cost Estimate" })).toBeVisible();
  await expect(page.getByText("Expected / Fair Market Scenario")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Compare scenarios" })).toBeVisible();
  expect(submitted.scope?.tasks).toBeDefined();
  expect(submitted.estimate?.explicit_tasks).toBeDefined();
  expect((submitted.scope?.tasks as Array<Record<string, unknown>>)[0]).toMatchObject({
    title: "Scope QA",
    role_code: "Quality Engineer",
    estimated_hours: 32,
  });
  expect((submitted.estimate?.explicit_tasks as Array<Record<string, unknown>>)[0]).toMatchObject({
    title: "Scope QA",
    role_code: "Quality Engineer",
    estimated_hours: 32,
  });
});

test("quotation upload opens detail with risk findings", async ({ page }) => {
  await mockAuthenticatedShell(page);
  const quotation = makeQuotation();
  let uploadCompleted = false;

  await page.route(`**/api/v1/projects/${projectId}/quotations/upload`, async (route) => {
    expect(route.request().method()).toBe("POST");
    uploadCompleted = true;
    await fulfillJson(route, quotation);
  });
  await page.route(`**/api/v1/quotations/${quotationId}`, async (route) => {
    await fulfillJson(route, quotation);
  });
  await page.route(`**/api/v1/projects/${projectId}/quotations`, async (route) => {
    await fulfillJson(route, [quotation]);
  });

  await page.goto(`/projects/${projectId}/quotations/upload`);
  await page.getByLabel("Quotation document").setInputFiles({
    name: "vendor-quotation.pdf",
    mimeType: "application/pdf",
    buffer: Buffer.from("%PDF-1.4 smoke test"),
  });
  await expect(page.getByText("vendor-quotation.pdf")).toBeVisible();
  await page.getByRole("button", { name: "Upload and review" }).click();
  await expect.poll(() => uploadCompleted).toBe(true);

  await expect(page).toHaveURL(new RegExp(`/projects/${projectId}/quotations/${quotationId}$`));
  await expect(page.getByRole("heading", { name: "Quotation review" })).toBeVisible();
  await expect(page.getByLabel("Vendor name")).toHaveValue("Example Vendor");
  await expect(page.getByText("Risk findings (1)")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Testing scope is unclear" })).toBeVisible();
  await expect(page.getByText("Can you confirm what testing is included?")).toBeVisible();
});

test("company discovery selects and compares two companies", async ({ page }) => {
  await mockAuthenticatedShell(page);
  const companies = [
    makeCompany(companyIds[0], "Northstar Software"),
    makeCompany(companyIds[1], "Riverbend Systems"),
  ];

  await page.route("**/api/v1/companies**", async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.pathname.endsWith("/compare")) {
      expect(request.method()).toBe("POST");
      const body = request.postDataJSON() as { company_ids: string[] };
      expect(body.company_ids).toEqual(companyIds);
      await fulfillJson(route, companies);
      return;
    }
    await fulfillJson(route, {
      items: companies,
      total: 2,
      page: 1,
      page_size: 20,
    });
  });

  await page.goto("/companies");
  await expect(page.getByRole("heading", { name: "Company discovery" })).toBeVisible();
  await expect(page.getByText("Northstar Software")).toBeVisible();
  await expect(page.getByText("Riverbend Systems")).toBeVisible();
  await page.getByRole("checkbox", { name: "Select Northstar Software for comparison" }).check();
  await page.getByRole("checkbox", { name: "Select Riverbend Systems for comparison" }).check();
  await page.getByRole("button", { name: "Compare selected (2/5)" }).click();

  await expect(page).toHaveURL(/\/companies\/compare\?ids=/);
  await expect(page.getByRole("heading", { name: "Side-by-Side Company Comparison" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Comparison Matrix (2 companies)" })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Northstar Software", exact: true })).toBeVisible();
  await expect(page.getByRole("columnheader", { name: "Riverbend Systems", exact: true })).toBeVisible();
});
