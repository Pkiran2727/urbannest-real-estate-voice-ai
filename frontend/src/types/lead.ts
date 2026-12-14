export interface Lead {
  lead_id: string;
  name: string;
  phone_number: string;
  phone_valid_e164?: boolean;
  phone_type?: string | null;
  email?: string | null;
  project_interest?: string | null;
  budget_min?: number | null;
  budget_max?: number | null;
  budget_range?: string | null;
  preferred_location?: string | null;
  bhk?: string | null;
  purchase_timeline?: string | null;
  preferred_language?: string | null;
  lead_source?: string | null;
  enquiry_date?: string | null;
  consent_status: string;
  consent_source?: string | null;
  consent_timestamp?: string | null;
  consent_purpose?: string | null;
  do_not_call: number;
  is_synthetic: number;
  live_dial_allowed: number;
  suppressed: number;
  lead_status: string;
  call_attempts: number;
  last_call_at?: string | null;
  interest_status: string;
  follow_up_date?: string | null;
  notes?: string | null;
  updated_at?: string | null;
  created_at?: string | null;
}

export interface LeadEvent {
  event_id: number;
  lead_id: string;
  event_type: string;
  details: string;
  created_at: string;
}

export interface LeadDetailResponse {
  lead: Lead;
  outcomes: CallOutcome[];
  events: LeadEvent[];
}

import type { CallOutcome } from "./call";
