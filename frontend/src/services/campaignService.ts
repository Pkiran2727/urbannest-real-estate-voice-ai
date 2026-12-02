import { apiPost } from "./apiClient";
import type { CampaignRunResponse } from "@/types/api";

export const campaignService = {
  run(count: number, projectFilter?: string): Promise<CampaignRunResponse> {
    return apiPost<CampaignRunResponse>(
      "/campaign/run",
      { count, project_filter: projectFilter || null },
      120000
    );
  },
};
