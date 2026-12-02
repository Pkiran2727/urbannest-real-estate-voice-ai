import { useQuery } from "@tanstack/react-query";
import { systemService } from "@/services/systemService";

export function useScenarios() {
  return useQuery({
    queryKey: ["scenarios"],
    queryFn: () => systemService.scenarios(),
    staleTime: 60000,
  });
}

export function useAuditLogs(limit = 30) {
  return useQuery({
    queryKey: ["audit", limit],
    queryFn: () => systemService.audit(limit),
    staleTime: 15000,
  });
}
