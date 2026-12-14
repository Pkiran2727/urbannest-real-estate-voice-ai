export function formatIST(utcStr?: string | null): string {
  if (!utcStr) return "—";
  const clean = utcStr.replace(" ", "T");
  const iso = clean.endsWith("Z") || clean.includes("+") ? clean : `${clean}Z`;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return utcStr;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(d) + " IST";
}

export function formatShortIST(utcStr?: string | null): string {
  if (!utcStr) return "—";
  const clean = utcStr.replace(" ", "T");
  const iso = clean.endsWith("Z") || clean.includes("+") ? clean : `${clean}Z`;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return utcStr;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(d);
}

export function maskPhoneNumber(phone?: string | null): string {
  if (!phone) return "Not provided";
  const s = phone.trim();
  if (s.startsWith("TEST-NUM")) return s;
  if (s.length <= 4) return "••••";
  return `${s.slice(0, 3)}••••${s.slice(-3)}`;
}

export function formatBudgetRange(min?: number | null, max?: number | null, fallback?: string | null): string {
  if (min != null && max != null) {
    return `₹${Math.round(min)}L – ₹${Math.round(max)}L`;
  }
  if (min != null) {
    return `₹${Math.round(min)}L+`;
  }
  return fallback || "Not shared";
}

export function getGreetingByIST(): string {
  const now = new Date();
  const hourStr = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    hour: "numeric",
    hour12: false,
  }).format(now);
  const hour = Number.parseInt(hourStr, 10);
  if (hour < 12) return "Good morning!";
  if (hour < 17) return "Good afternoon!";
  return "Good evening!";
}

export function getCurrentISTClock(): string {
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    weekday: "short",
    day: "2-digit",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
    hour12: true,
  }).format(new Date()) + " IST";
}
