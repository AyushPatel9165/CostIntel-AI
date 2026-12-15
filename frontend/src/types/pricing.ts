export interface PricingSource {
  id: string;
  name: string;
  source_type: string;
  source_url: string | null;
  license: string | null;
  region: string;
  currency: string;
  collection_date: string;
  verification_status: string;
  is_demo: boolean;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface RegionalRateRecord {
  id: string;
  role_id: string;
  role_code: string;
  role_name: string;
  source_id: string;
  source_name: string;
  source_url: string | null;
  region: string;
  city: string | null;
  rate_type: string;
  currency: string;
  unit: string;
  hourly_rate: string | number;
  annual_salary: string | number | null;
  collection_date: string | null;
  effective_date: string;
  expires_at: string | null;
  verification_status: string;
  is_demo: boolean;
  updated_at: string;
}

export interface ExchangeRateRecord {
  id: string;
  base_currency: string;
  target_currency: string;
  rate: string | number;
  rate_timestamp: string;
  source_name: string;
  source_url: string | null;
  is_demo: boolean;
  created_at: string;
}

export interface DatasetInventoryRecord {
  id: string;
  name: string;
  dataset_type: string;
  source_url: string | null;
  license: string | null;
  region: string;
  currency: string;
  collection_date: string;
  record_count: number;
  columns: string[];
  target_variable: string | null;
  unit: string;
  missing_values_count: number;
  data_quality_status: string;
  verification_status: string;
  is_demo: boolean;
  raw_file_path: string | null;
  created_at: string;
  updated_at: string;
}

export interface ImportBatchRecord {
  id: string;
  template_type: string;
  original_filename: string;
  stored_file_path: string;
  dry_run: boolean;
  status: string;
  total_rows: number;
  valid_rows: number;
  invalid_rows: number;
  row_errors: Array<{ row_number: number; field: string; error: string }>;
  created_at: string;
}

export interface RoleOption {
  code: string;
  name: string;
  category: string;
}
