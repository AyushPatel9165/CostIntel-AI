export interface ChatSource {
  type: string;
  id: string;
  label: string;
  source_url?: string;
  retrieved_at?: string;
  verification_status?: string;
  is_demo?: boolean;
}

export interface ChatMessageItem {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  intent: string | null;
  tool_calls: Array<Record<string, unknown>>;
  sources: ChatSource[];
  cards: {
    estimate_card?: Record<string, unknown>;
    company_cards?: Array<Record<string, unknown>>;
    quotation_card?: Record<string, unknown>;
  };
  created_at: string;
}

export interface ConversationItem {
  id: string;
  organization_id: string;
  user_id: string;
  project_id: string | null;
  title: string;
  llm_consent_given: boolean;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends ConversationItem {
  messages: ChatMessageItem[];
}
