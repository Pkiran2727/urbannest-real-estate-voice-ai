import type { ReactNode } from "react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "sonner";
import { OperatorAuthGate } from "@/components/auth/OperatorAuthGate";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={queryClient}>
      <OperatorAuthGate>{children}</OperatorAuthGate>
      <Toaster position="top-right" richColors />
    </QueryClientProvider>
  );
}
