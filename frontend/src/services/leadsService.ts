import { apiGet } from "./apiClient";
import type { Lead, LeadDetailResponse } from "@/types/lead";

export interface LeadsQuery {
  limit?: number;
  interest?: string;
  consent?: string;
  suppressed?: number;
}

export const leadsService = {
  list(params: LeadsQuery = {}): Promise<Lead[]> {
    const q = new URLSearchParams();
    q.set("limit", String(params.limit ?? 500));
    if (params.interest && params.interest !== "ALL") q.set("interest", params.interest);
    if (params.consent && params.consent !== "ALL") q.set("consent", params.consent);
    if (params.suppressed !== undefined) q.set("suppressed", String(params.suppressed));
    return apiGet<Lead[]>(`/leads?${q.toString()}`);
  },

  detail(leadId: string, unmask = false): Promise<LeadDetailResponse> {
    const qs = unmask ? "?unmask=true" : "";
    return apiGet<LeadDetailResponse>(`/leads/${encodeURIComponent(leadId)}${qs}`);
  },
};
