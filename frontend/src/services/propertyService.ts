import { apiGet } from "./apiClient";
import type { BrochureSearchResult, Project, ProjectDetailResponse } from "@/types/property";

export const propertyService = {
  list(): Promise<Project[]> {
    return apiGet<Project[]>("/projects");
  },

  detail(projectName: string): Promise<ProjectDetailResponse> {
    return apiGet<ProjectDetailResponse>(`/projects/${encodeURIComponent(projectName)}`);
  },

  searchBrochures(q: string, limit = 4): Promise<{ query: string; results: BrochureSearchResult[] }> {
    return apiGet<{ query: string; results: BrochureSearchResult[] }>(
      `/brochures/search?q=${encodeURIComponent(q)}&limit=${limit}`
    );
  },
};
