export interface ConversationTurn {
  role: "assistant" | "customer" | "user" | string;
  text: string;
  audio?: string | null;
}

export interface CallOutcome {
  attempt_id: string;
  lead_id: string;
  lead_name?: string | null;
  status: string;
  interest: string;
  budget_min?: number | null;
  budget_max?: number | null;
  preferred_location?: string | null;
  bhk?: string | null;
  purchase_timeline?: string | null;
  project_name?: string | null;
  site_visit_requested: number;
  site_visit_date?: string | null;
  callback_at?: string | null;
  language_used?: string | null;
  summary?: string | null;
  transcript?: string | null;
  audio_path?: string | null;
  human_review_required?: number;
  notes?: string | null;
  created_at: string;
}

export interface CallStartResponse {
  call_status: string;
  lead_id: string;
  lead_name?: string;
  language: string;
  assistant_greeting: string;
  assistant_audio_path?: string | null;
  turns: ConversationTurn[];
}

export interface SimulationStateResponse {
  lead_id: string;
  user_text: string;
  eligible: boolean;
  gate_reason?: string;
  language: string;
  selected_project?: string;
  assistant_text: string;
  assistant_audio_path?: string | null;
  turns: ConversationTurn[];
  extracted_requirements?: {
    budget_min?: number | null;
    budget_max?: number | null;
    preferred_location?: string | null;
    bhk?: string | null;
    purchase_timeline?: string | null;
    project_name?: string | null;
  };
  interest_classification: string;
  status: string;
  site_visit_requested?: boolean;
  human_review_required?: boolean;
  summary?: string;
}

export interface DialLiveResponse {
  status: string;
  call_sid: string;
  attempt_id?: string;
  to: string;
  from: string;
  webhook_url: string;
}
