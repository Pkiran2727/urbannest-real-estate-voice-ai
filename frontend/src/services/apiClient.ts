export const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ||
  "http://localhost:8005";

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.status = status;
    this.detail = detail;
  }
}

interface RequestOptions extends RequestInit {
  timeoutMs?: number;
  retries?: number;
}

async function rawRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { timeoutMs = 15000, headers, ...rest } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...headers,
      },
    });

    if (!res.ok) {
      let detail = `${res.status} ${res.statusText}`;
      try {
        const body = await res.json();
        if (body?.detail) detail = String(body.detail);
      } catch {
        const txt = await res.text().catch(() => "");
        if (txt) detail = txt;
      }
      throw new ApiError(res.status, detail);
    }

    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new ApiError(408, "Request timed out. Verify FastAPI backend is reachable.");
    }
    throw new ApiError(
      0,
      err instanceof Error ? err.message : "Unable to connect to UrbanNest FastAPI backend."
    );
  } finally {
    clearTimeout(timer);
  }
}

export async function apiGet<T>(path: string, retries = 1, timeoutMs = 12000): Promise<T> {
  let lastErr: unknown;
  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      return await rawRequest<T>(path, { method: "GET", timeoutMs });
    } catch (err) {
      lastErr = err;
      if (err instanceof ApiError && err.status >= 400 && err.status < 500 && err.status !== 408) {
        throw err;
      }
    }
  }
  throw lastErr;
}

/**
 * POST helper intentionally never retries automatically so call initiations
 * and campaign triggers cannot produce duplicate side effects.
 */
export async function apiPost<T>(path: string, body?: unknown, timeoutMs = 45000): Promise<T> {
  return rawRequest<T>(path, {
    method: "POST",
    body: body !== undefined ? JSON.stringify(body) : undefined,
    timeoutMs,
  });
}

export function resolveBackendAudioUrl(audioPath?: string | null): string | null {
  if (!audioPath) return null;
  const normalized = audioPath.replace(/\\/g, "/");
  const filename = normalized.split("/").pop();
  if (!filename) return null;
  if (normalized.includes("static_audio/")) {
    return `${API_BASE_URL}/audio/${filename}`;
  }
  if (normalized.includes("exports/audio/") || filename.endsWith(".mp3")) {
    return `${API_BASE_URL}/sim-audio/${filename}`;
  }
  return `${API_BASE_URL}/audio/${filename}`;
}
