import { apiGet, apiPost } from "./apiClient";
import type {
  AuditResponse,
  CallScenario,
  HealthResponse,
  ScenarioRunResponse,
  SystemStatusResponse,
} from "@/types/api";

export const systemService = {
  health(): Promise<HealthResponse> {
    return apiGet<HealthResponse>("/health", 1, 5000);
  },

  systemStatus(): Promise<SystemStatusResponse> {
    return apiGet<SystemStatusResponse>("/system/status", 1, 6000);
  },

  audit(limit = 30): Promise<AuditResponse> {
    return apiGet<AuditResponse>(`/audit?limit=${limit}`);
  },

  scenarios(): Promise<CallScenario[]> {
    return apiGet<CallScenario[]>("/scenarios");
  },

  runScenario(scenarioId: string): Promise<ScenarioRunResponse> {
    return apiPost<ScenarioRunResponse>(`/scenarios/${encodeURIComponent(scenarioId)}/run`, undefined, 30000);
  },
};
