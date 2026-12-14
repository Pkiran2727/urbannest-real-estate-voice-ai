import { apiDelete, apiGet, apiPost, setCsrfToken } from "./apiClient";

export interface AuthSessionStatus {
  auth_configured: boolean;
  authenticated: boolean;
  csrf_token?: string | null;
}

export const authService = {
  async status(): Promise<AuthSessionStatus> {
    const res = await apiGet<AuthSessionStatus>("/auth/session", 0, 8000);
    setCsrfToken(res.authenticated ? res.csrf_token || null : null);
    return res;
  },

  async login(token: string): Promise<{ authenticated: boolean; csrf_token?: string | null }> {
    const res = await apiPost<{ authenticated: boolean; csrf_token?: string | null }>("/auth/session", { token });
    setCsrfToken(res.csrf_token || null);
    return res;
  },

  async logout(): Promise<void> {
    try {
      await apiDelete<{ authenticated: boolean }>("/auth/session");
    } finally {
      setCsrfToken(null);
    }
  },
};
