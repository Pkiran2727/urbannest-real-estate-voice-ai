import { useQuery } from "@tanstack/react-query";
import { systemService } from "@/services/systemService";

export function useSystemHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => systemService.health(),
    refetchInterval: 30000,
    retry: 1,
  });
}

export function useSystemStatus() {
  return useQuery({
    queryKey: ["system-status"],
    queryFn: () => systemService.systemStatus(),
    staleTime: 15000,
    retry: 1,
  });
}
