import { apiGet, apiPost } from "./apiClient";
import type {
  CallOutcome,
  CallStartResponse,
  ConversationTurn,
  DialLiveResponse,
  SimulationStateResponse,
} from "@/types/call";

export const callsService = {
  listOutcomes(limit = 50): Promise<CallOutcome[]> {
    return apiGet<CallOutcome[]>(`/outcomes?limit=${limit}`);
  },

  listLiveCalls(limit = 20): Promise<CallOutcome[]> {
    return apiGet<CallOutcome[]>(`/live-calls?limit=${limit}`);
  },

  startSimulation(leadId: string, language?: string): Promise<CallStartResponse> {
    const q = new URLSearchParams({ lead_id: leadId });
    if (language) q.set("language", language);
    return apiPost<CallStartResponse>(`/call/start?${q.toString()}`);
  },

  sendTurn(payload: {
    lead_id: string;
    user_text: string;
    project_name?: string;
    language?: string;
    turns?: ConversationTurn[];
  }): Promise<SimulationStateResponse> {
    return apiPost<SimulationStateResponse>("/call/turn", payload);
  },

  dialLive(payload: {
    to_number: string;
    lead_id: string;
    host_url: string;
  }): Promise<DialLiveResponse> {
    return apiPost<DialLiveResponse>("/dial", payload, 20000);
  },
};
