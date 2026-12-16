import type { ScopeTask } from "@/types/requirement";

export interface WbsTaskLine {
  title: string;
  role_code: string;
  role_name: string;
  complexity: string;
  base_hours: number;
  scenario_hours: number;
  risk_allowance_hours: number;
  hourly_rate: number | null;
  line_cost: number | null;
  rate_source: string;
  is_demo: boolean;
  rate_missing: boolean;
  infrastructure_requirement: string;
  dependencies: string[];
}

export interface ScenarioBreakdown {
  scenario: "minimum" | "expected" | "premium";
  hours_factor: number;
  total_hours: number;
  timeline_weeks: number;
  development_cost: number;
  infrastructure_setup: number;
  software_licenses: number;
  third_party_services: number;
  qa_and_testing: number;
  project_management: number;
  deployment: number;
  subtotal_before_contingency: number;
  contingency: number;
  taxable_base: number;
  applicable_taxes: number;
  total_project_cost: number;
  monthly_cloud: number;
  monthly_apis: number;
  monthly_subscriptions: number;
  monthly_monitoring: number;
  monthly_support: number;
  recurring_monthly_cost: number;
  annual_maintenance: number;
  annual_cost: number;
  assumptions: string[];
  wbs_tasks: WbsTaskLine[];
}

export interface ConfigSnapshotEntry {
  value: string;
  unit: string;
  justification: string;
}

export interface CostEstimate {
  id: string;
  project_id: string;
  organization_id: string;
  requirement_id: string | null;
  engine_version: string;
  currency: string;
  region: string;
  city: string | null;
  rate_type: string;
  confidence_level: string;
  data_coverage_pct: string | number;
  uses_demo_rates: boolean;
  missing_rates_count: number;
  warnings: string[];
  scenarios: {
    minimum: ScenarioBreakdown;
    expected: ScenarioBreakdown;
    premium: ScenarioBreakdown;
  };
  config_snapshot: Record<string, ConfigSnapshotEntry>;
  component_sourcing?: Record<string, string>;
  is_partial?: boolean;
  estimate_status?: string;
  missing_roles?: string[];
  rate_type_notice?: string | null;
  created_at: string;
}

export interface EstimateCreatePayload {
  project_id?: string;
  project_name?: string;
  business_objective?: string;
  category: string;
  modules: string[];
  integrations: string[];
  complexity_level: "low" | "medium" | "high" | "enterprise";
  security_level: "standard" | "enhanced" | "regulated";
  data_volume: "low" | "medium" | "high" | "enterprise";
  region: string;
  city?: string;
  rate_type: "employee" | "freelancer" | "agency" | "consulting" | "enterprise";
  currency: string;
  explicit_tasks?: Array<Omit<ScopeTask, "id">>;
}
