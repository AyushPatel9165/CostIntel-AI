export interface KnowledgeDocumentItem {
  id: string;
  organization_id: string | null;
  title: string;
  document_type: string;
  source_url: string;
  publisher: string;
  license: string;
  retrieved_at: string;
  verification_status: string;
  visibility: string;
  is_demo: boolean;
  original_filename: string | null;
  ingestion_status: string;
  ingestion_error: string | null;
  chunk_count: number;
  created_at: string;
  updated_at: string;
}

export interface KnowledgeSearchHit {
  document_id: string;
  title: string;
  document_type: string;
  source_url: string;
  publisher: string;
  license: string;
  retrieved_at: string;
  verification_status: string;
  visibility: string;
  is_demo: boolean;
  page_or_section: string | null;
  chunk_text: string;
  score: number;
}

export interface KnowledgeSearchResult {
  found: boolean;
  mode: string;
  semantic_available: boolean;
  message: string;
  hits: KnowledgeSearchHit[];
}

export interface SimilarProjectItem {
  project_id: string;
  name: string;
  category: string;
  similarity_score: number;
  estimate_id: string | null;
  currency: string;
  expected_cost: number | null;
}
