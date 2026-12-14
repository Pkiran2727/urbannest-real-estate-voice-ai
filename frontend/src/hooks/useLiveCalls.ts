import { useQuery } from "@tanstack/react-query";
import { callsService } from "@/services/callsService";

export function useLiveCalls(polling = false, limit = 20) {
  return useQuery({
    queryKey: ["live-calls", limit],
    queryFn: () => callsService.listLiveCalls(limit),
    refetchInterval: polling ? 3000 : false,
  });
}

export function useOutcomes(limit = 50) {
  return useQuery({
    queryKey: ["outcomes", limit],
    queryFn: () => callsService.listOutcomes(limit),
    staleTime: 10000,
  });
}
