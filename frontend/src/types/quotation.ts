export interface QuotationLineItem {
  id?: string;
  title: string;
  category: string;
  amount: number | string;
  currency: string;
  is_recurring: boolean;
  notes?: string | null;
}

export interface RiskFinding {
  id: string;
  quotation_id: string;
  finding_type: string;
  severity: "low" | "medium" | "high";
  confidence: string;
  title: string;
  explanation: string;
  evidence: Record<string, unknown>;
  suggested_question: string;
  created_at: string;
}

export interface QuotationRecord {
  id: string;
  organization_id: string;
  project_id: string;
  document_id: string | null;
  estimate_id: string | null;
  vendor_name: string;
  quoted_amount: number | string | null;
  currency: string;
  scope_summary: string;
  modules: string[];
  timeline_weeks: number | string | null;
  timeline_text: string;
  team_composition: string;
  technology_stack: string[];
  infrastructure: string;
  maintenance_terms: string;
  payment_terms: string;
  exclusions: string[];
  warranty: string;
  support_terms: string;
  recurring_charges: number | string | null;
  recurring_charges_note: string;
  extraction_provider: string;
  llm_consent_given: boolean;
  status: string;
  comparison_summary: Record<string, unknown> | null;
  ocr_status?: string | null;
  line_items: QuotationLineItem[];
  findings: RiskFinding[];
  created_at: string;
  updated_at: string;
}
