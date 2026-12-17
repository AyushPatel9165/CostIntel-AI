export interface CurrencyTotalItem {
  currency: string;
  estimate_count: number;
  total_expected_value: string;
  average_expected_cost: string;
  min_expected_cost: string;
  max_expected_cost: string;
  includes_demo_data: boolean;
}

export interface CategoryCostItem {
  category: string;
  currency: string;
  project_count: number;
  estimate_count: number;
  total_expected_cost: string;
  average_expected_cost: string;
}

export interface RegionalComparisonItem {
  region: string;
  city: string | null;
  currency: string;
  estimate_count: number;
  average_expected_cost: string;
  uses_demo_rates: boolean;
}

export interface ComplexityCountItem {
  complexity: string;
  count: number;
}

export interface CompanyComparisonActivity {
  total_companies_in_db: number;
  demo_companies_count: number;
  verified_companies_count: number;
  comparison_events_count: number;
  last_activity_at: string | null;
}

export interface RecentEstimateItem {
  id: string;
  project_id: string;
  project_name: string;
  category: string;
  region: string;
  city: string | null;
  currency: string;
  minimum_total: string;
  expected_total: string;
  premium_total: string;
  confidence_level: string;
  uses_demo_rates: boolean;
  created_at: string;
}

export interface RecentQuotationItem {
  id: string;
  project_id: string;
  project_name: string;
  vendor_name: string;
  quoted_amount: string | null;
  currency: string;
  status: string;
  findings_count: number;
  created_at: string;
}

export interface DashboardSummary {
  is_empty: boolean;
  projects_analyzed: number;
  estimates_count: number;
  quotations_count: number;
  includes_demo_data: boolean;
  currency_totals: CurrencyTotalItem[];
  cost_breakdown_by_category: CategoryCostItem[];
  regional_pricing_comparison: RegionalComparisonItem[];
  complexity_distribution: ComplexityCountItem[];
  company_comparison_activity: CompanyComparisonActivity;
  recent_estimates: RecentEstimateItem[];
  recent_quotations: RecentQuotationItem[];
}

export interface ProjectReportItem {
  id: string;
  organization_id: string;
  project_id: string;
  estimate_id: string | null;
  report_format: "pdf" | "xlsx";
  title: string;
  file_size_bytes: number;
  uses_demo_data: boolean;
  confidence_level: string;
  created_at: string;
}

export interface AuditLogItem {
  id: string;
  organization_id: string | null;
  user_id: string | null;
  action: string;
  resource_type: string;
  resource_id: string | null;
  details: Record<string, unknown> | null;
  ip_address: string | null;
  created_at: string;
}

export interface FreshnessItem {
  category: string;
  name: string;
  verification_status: string;
  is_demo: boolean;
  last_updated: string;
  age_days: number;
  freshness_status: string;
  source_url: string | null;
}

export interface VerificationSummaryBucket {
  domain: string;
  counts: Record<string, number>;
}

export interface AdminOverviewResponse {
  counts: {
    org_users: number;
    org_audit_logs: number;
    pricing_sources: number;
    regional_rates: number;
    companies: number;
    datasets: number;
    knowledge_documents: number;
  };
  data_freshness: FreshnessItem[];
  source_verification_summary: VerificationSummaryBucket[];
  ml_models_status: {
    status: string;
    message: string;
    models: string[];
    non_demo_records_count?: number;
    target_records?: number;
  };
}
