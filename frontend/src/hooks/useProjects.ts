import { useQuery } from "@tanstack/react-query";
import { propertyService } from "@/services/propertyService";

export function useProjects() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: () => propertyService.list(),
    staleTime: 60000,
  });
}

export function useProjectDetail(projectName?: string | null) {
  return useQuery({
    queryKey: ["project", projectName],
    queryFn: () => propertyService.detail(projectName!),
    enabled: Boolean(projectName),
  });
}
