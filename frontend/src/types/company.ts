export interface FactorContribution {
  factor: string;
  weight: number;
  raw_score: number | null;
  contribution: number;
  status: "known" | "unknown";
  explanation: string;
}

export interface CompanyServiceItem {
  id: string;
  service_name: string;
  category: string;
  description: string | null;
  provenance_status: string;
  source_url: string;
  retrieved_at: string;
}

export interface CompanyPortfolioItem {
  id: string;
  title: string;
  item_type: string;
  industry: string | null;
  technologies: string[];
  summary: string | null;
  source_url: string;
  retrieved_at: string;
  provenance_status: string;
}

export interface CompanyReviewItem {
  id: string;
  platform: string;
  rating: string | number;
  review_count: number;
  review_date: string;
  source_url: string;
  retrieved_at: string;
  credibility_note: string | null;
  provenance_status: string;
}

export interface CompanyCertificationItem {
  id: string;
  name: string;
  issuer: string | null;
  valid_until: string | null;
  source_url: string;
  retrieved_at: string;
  provenance_status: string;
}

export interface CompanySummary {
  id: string;
  name: string;
  slug: string;
  official_website: string | null;
  country: string;
  city: string | null;
  company_category: string;
  industry_focus: string[];
  technology_specialization: string[];
  public_team_size: string | null;
  years_experience: number | null;
  delivery_model: string | null;
  support_model: string | null;
  public_pricing_min: string | number | null;
  public_pricing_max: string | number | null;
  public_pricing_currency: string | null;
  verification_status: string;
  last_verified_at: string | null;
  is_demo: boolean;
  overall_score: number;
  data_coverage_pct: number;
  factor_contributions: FactorContribution[];
}

export interface CompanyDetail extends CompanySummary {
  headquarters: string | null;
  public_partnerships: string[];
  public_client_references: string[];
  public_pricing_note: string | null;
  public_contact_email: string | null;
  public_contact_phone: string | null;
  source_urls: string[];
  field_provenance: Record<string, { status: string; source_url: string; retrieved_at: string }>;
  services: CompanyServiceItem[];
  portfolio: CompanyPortfolioItem[];
  reviews: CompanyReviewItem[];
  certifications: CompanyCertificationItem[];
  updated_at: string;
}

export interface CompanyListResponse {
  items: CompanySummary[];
  total: number;
  page: number;
  page_size: number;
}
