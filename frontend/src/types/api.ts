export interface HealthResponse {
  status: string;
  service: string;
  mode: "live_telephony" | "simulation_only" | string;
  live_dial_allowed: boolean;
  database: string;
}

export interface SystemStatusResponse {
  backend: { status: string; mode: string };
  database: { status: string; counts: Record<string, number>; error?: string };
  ollama: {
    status: string;
    base_url: string;
    configured_model: string;
    model_available: boolean;
    available_models: string[];
  };
  cloud_llm: {
    sarvam_configured: boolean;
    groq_configured: boolean;
    status: string;
  };
  stt: { engine: string; status: string; languages: string[] };
  tts: { provider: string; status: string; voice: string };
  simulator_tts?: { provider: string; status: string };
  telephony_tts?: { provider: string; status: string; voice: string };
  telephony: {
    provider: string;
    status: string;
    live_dial_allowed: boolean;
    credentials_configured: boolean;
    caller_id_configured: boolean;
  };
  consent_policy?: {
    max_age_days: number;
    policy_note?: string;
  };
  knowledge_base: { status: string; collection: string; points_count: number };
}

export interface CallScenario {
  scenario_id: string;
  category: string;
  customer_behavior: string;
  expected_agent_behavior: string;
}

export interface ScenarioRunResponse {
  scenario: CallScenario;
  input_utterance: string;
  agent_response: string;
  language: string;
  interest: string;
  status: string;
}

export interface CampaignResultItem {
  lead_id: string;
  status: string;
  interest?: string;
  summary?: string;
  error?: string;
  eligible?: boolean;
}

export interface CampaignRunResponse {
  campaign_completed: boolean;
  leads_called: number;
  results: CampaignResultItem[];
}

export interface AuditResponse {
  events: Array<{
    event_id: number;
    lead_id: string;
    event_type: string;
    details: string;
    created_at: string;
  }>;
  ingestion_events: Array<{
    event_id: number;
    source_file: string;
    total_rows: number;
    inserted: number;
    updated: number;
    rejected: number;
    status: string;
    details: string;
    created_at: string;
  }>;
  rejected_rows: Array<{
    row_id: number;
    source_file: string;
    lead_id: string;
    rejection_reason: string;
    raw_data: string;
    created_at: string;
  }>;
}
