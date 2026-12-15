export interface Organization {
  id: string;
  name: string;
  slug: string;
  country: string;
  city: string | null;
  is_active: boolean;
  created_at: string;
}

export interface User {
  id: string;
  organization_id: string;
  email: string;
  full_name: string;
  role: "owner" | "admin" | "analyst" | "member" | "viewer";
  is_active: boolean;
  llm_consent_default: boolean;
  default_region: string;
  default_city: string | null;
  default_rate_type: "employee" | "freelancer" | "agency" | "consulting" | "enterprise";
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  csrf_token?: string;
  user: User;
  organization: Organization;
}

export interface Project {
  id: string;
  organization_id: string;
  created_by_user_id: string | null;
  name: string;
  description: string | null;
  category: string;
  target_country: string;
  target_city: string | null;
  currency: string;
  status: string;
  created_at: string;
  updated_at: string;
}
