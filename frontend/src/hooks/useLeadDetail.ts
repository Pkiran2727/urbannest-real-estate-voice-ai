import { useQuery } from "@tanstack/react-query";
import { leadsService } from "@/services/leadsService";

export function useLeadDetail(leadId?: string) {
  return useQuery({
    queryKey: ["lead", leadId],
    queryFn: () => leadsService.detail(leadId!),
    enabled: Boolean(leadId),
  });
}
