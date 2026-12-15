export interface ProjectRequirement {
  id: string;
  project_id: string;
  organization_id: string;
  category: string;
  business_objective: string | null;
  raw_description: string | null;
  functional_requirements: string[];
  non_functional_requirements: string[];
  modules: string[];
  user_roles: string[];
  integrations: string[];
  security_level: string;
  complexity_level: string;
  data_volume: string;
  performance_requirements: string | null;
  scalability: string | null;
  availability_tier: string;
  deployment_type: string;
  maintenance_requirements: string | null;
  missing_fields: string[];
  follow_up_questions: string[];
  analyzer_provider: string;
  rate_type: string;
  region: string;
  city: string | null;
  currency: string;
  privacy_notice: string | null;
  updated_at: string;
}

export interface ScopeModule {
  id: string;
  name: string;
  complexity: string;
  sort_order: number;
}

export interface ScopeTask {
  id?: string;
  title: string;
  role_code: string;
  complexity: string;
  estimated_hours: number | string;
  risk_allowance_hours: number | string;
  infrastructure_requirement: string | null;
  dependencies: string[];
}

export interface ScopeBreakdown {
  project_id: string;
  modules: ScopeModule[];
  tasks: ScopeTask[];
  hours_source: string;
}
