import { useQuery } from "@tanstack/react-query";
import { leadsService, type LeadsQuery } from "@/services/leadsService";

export function useLeads(params: LeadsQuery = {}) {
  return useQuery({
    queryKey: ["leads", params],
    queryFn: () => leadsService.list(params),
    staleTime: 15000,
  });
}
