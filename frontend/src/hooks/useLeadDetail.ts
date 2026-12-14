import { useQuery } from "@tanstack/react-query";
import { leadsService } from "@/services/leadsService";

export function useLeadDetail(leadId?: string, unmask = false) {
  return useQuery({
    queryKey: ["lead", leadId, unmask],
    queryFn: () => leadsService.detail(leadId!, unmask),
    enabled: Boolean(leadId),
  });
}
