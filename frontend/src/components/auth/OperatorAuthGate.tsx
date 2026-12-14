import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import { Building2, KeyRound, Lock } from "lucide-react";
import { useQueryClient } from "@tanstack/react-query";
import { authService, type AuthSessionStatus } from "@/services/authService";
import { ApiError, registerUnauthorizedHandler, setCsrfToken } from "@/services/apiClient";
import { Button, Input, Panel } from "@/components/ui/primitives";
import { LoadingState } from "@/components/common/LoadingState";

interface AuthContextValue {
  authenticated: boolean;
  logout: () => Promise<void>;
}

const OperatorAuthContext = createContext<AuthContextValue>({
  authenticated: false,
  logout: async () => {},
});

export function useOperatorAuth() {
  return useContext(OperatorAuthContext);
}

export function OperatorAuthGate({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [status, setStatus] = useState<AuthSessionStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [connError, setConnError] = useState<string | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const checkSession = useCallback(async () => {
    setLoading(true);
    setConnError(null);
    try {
      const s = await authService.status();
      setStatus(s);
    } catch (err) {
      setConnError(
        err instanceof Error ? err.message : "Unable to reach UrbanNest FastAPI backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void checkSession();
  }, [checkSession]);

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      setCsrfToken(null);
      setStatus((prev) => (prev ? { ...prev, authenticated: false } : { auth_configured: true, authenticated: false }));
    });
    return () => registerUnauthorizedHandler(null);
  }, []);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    const tok = tokenInput.trim();
    if (!tok) return;
    setSubmitting(true);
    setFormError(null);
    try {
      await authService.login(tok);
      setTokenInput("");
      setStatus({ auth_configured: true, authenticated: true });
      await queryClient.invalidateQueries();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.detail : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  const logout = useCallback(async () => {
    await authService.logout();
    queryClient.clear();
    setStatus((prev) => (prev ? { ...prev, authenticated: false } : prev));
  }, [queryClient]);

  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF9F6] p-4">
        <LoadingState label="Verifying operator session..." />
      </div>
    );
  }

  if (connError) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF9F6] p-4">
        <Panel className="w-full max-w-md p-6">
          <div className="flex items-center gap-2.5 text-[#141619]">
            <Building2 className="h-5 w-5 text-[#0F5C4D]" />
            <h1 className="text-[16px] font-semibold">UrbanNest Backend Unreachable</h1>
          </div>
          <p className="mt-2 text-[13px] text-[#5B616E]">{connError}</p>
          <Button variant="primary" className="mt-4 w-full" onClick={() => void checkSession()}>
            Retry Connection
          </Button>
        </Panel>
      </div>
    );
  }

  if (!status?.authenticated) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#FAF9F6] p-4">
        <Panel className="w-full max-w-md p-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-[8px] bg-[#0F5C4D] text-white">
              <Building2 className="h-4 w-4" />
            </div>
            <div>
              <h1 className="text-[16px] font-semibold text-[#141619]">
                UrbanNest Operator Access
              </h1>
              <p className="text-[12px] text-[#5B616E]">
                Sales & Voice CRM Operations
              </p>
            </div>
          </div>

          {!status?.auth_configured ? (
            <div className="mt-5 rounded-[8px] border border-[#F5DEC0] bg-[#FEF7EC] p-3.5 text-[12px] text-[#9A5B13]">
              <div className="flex items-center gap-1.5 font-semibold">
                <Lock className="h-3.5 w-3.5" />
                Operator token not configured on backend
              </div>
              <p className="mt-1 leading-relaxed">
                Set <code className="font-mono">URBANNEST_OPERATOR_TOKEN</code> in the backend environment and restart FastAPI to enable operator authentication.
              </p>
              <Button
                variant="secondary"
                size="sm"
                className="mt-3"
                onClick={() => void checkSession()}
              >
                Re-check Status
              </Button>
            </div>
          ) : (
            <form onSubmit={handleLogin} className="mt-5 space-y-4">
              <div>
                <label
                  htmlFor="operator-token"
                  className="block text-[12px] font-medium text-[#141619]"
                >
                  Operator Access Token
                </label>
                <div className="relative mt-1.5">
                  <KeyRound className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#8A909B]" />
                  <Input
                    id="operator-token"
                    type="password"
                    autoComplete="current-password"
                    value={tokenInput}
                    onChange={(e) => setTokenInput(e.target.value)}
                    placeholder="Enter backend URBANNEST_OPERATOR_TOKEN"
                    className="pl-8"
                  />
                </div>
                <p className="mt-1.5 text-[11px] text-[#8A909B]">
                  Validated server-side via HttpOnly session cookie; credentials are never stored in browser bundles.
                </p>
              </div>

              {formError && (
                <div className="rounded-[6px] border border-[#F5C7C4] bg-[#FDF2F2] px-3 py-2 text-[12px] text-[#B42318]">
                  {formError}
                </div>
              )}

              <Button
                type="submit"
                variant="primary"
                className="w-full"
                disabled={submitting || !tokenInput.trim()}
              >
                {submitting ? "Verifying..." : "Sign In"}
              </Button>
            </form>
          )}
        </Panel>
      </div>
    );
  }

  return (
    <OperatorAuthContext.Provider value={{ authenticated: true, logout }}>
      {children}
    </OperatorAuthContext.Provider>
  );
}
