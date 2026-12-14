import type { Lead } from "@/types/lead";

export const STRICT_E164_RE = /^\+[1-9]\d{7,14}$/;

// Unambiguous full ISO-8601 timestamp with explicit timezone designator (Z or +/-HH:MM / +/-HHMM).
// Rejects date-only strings and naive timestamps without an explicit timezone offset.
export const ISO_TZ_TIMESTAMP_RE =
  /^(\d{4})-(\d{2})-(\d{2})[T ](\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,6}))?(Z|([+-])(\d{2}):?(\d{2}))$/;

export const APPROVED_CONSENT_PURPOSES = new Set([
  "property_sales_call",
  "real_estate_enquiry_callback",
  "real_estate_sales_call",
  "property_enquiry_follow_up",
  "property_consultation_call",
  "voice_sales_follow_up",
  "outbound_voice_enquiry",
]);

export const DEFAULT_CONSENT_MAX_AGE_DAYS = 365;
const MS_PER_DAY = 86_400_000;

export function normalizeE164(phone?: string | null): string {
  return (phone || "").trim().replace(/[\s\-()]+/g, "");
}

export function isStrictE164(phone: string): boolean {
  return Boolean(phone) && !phone.toUpperCase().startsWith("TEST-NUM") && STRICT_E164_RE.test(phone);
}

/**
 * Parse a full ISO-8601 timestamp with an explicit timezone into a UTC Date.
 * Supports years 0001–9999 without JS Date.UTC()'s 0–99 -> 1900–1999 remapping.
 * Note: JavaScript Date has millisecond precision; sub-millisecond digits (4–6)
 * are truncated to milliseconds (up to <1ms difference vs Python microsecond datetime).
 */
export function parseConsentTimestamp(rawTs?: string | null): Date | null {
  const s = (rawTs || "").trim();
  if (!s) return null;
  const m = ISO_TZ_TIMESTAMP_RE.exec(s);
  if (!m) return null;

  const year = Number(m[1]);
  const month = Number(m[2]);
  const day = Number(m[3]);
  const hour = Number(m[4]);
  const minute = Number(m[5]);
  const second = Number(m[6]);
  const frac = m[7] || "";
  const tzToken = m[8];

  // Match Python datetime MINYEAR=1, MAXYEAR=9999 (reject year 0000)
  if (year < 1 || year > 9999) return null;
  if (month < 1 || month > 12) return null;
  const isLeap = (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
  const daysInMonth = [31, isLeap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  if (day < 1 || day > daysInMonth[month - 1]) return null;

  if (hour < 0 || hour > 23) return null;
  if (minute < 0 || minute > 59) return null;
  if (second < 0 || second > 59) return null;

  let offsetMinutes = 0;
  if (tzToken !== "Z") {
    const sign = m[9] === "-" ? -1 : 1;
    const tzHour = Number(m[10]);
    const tzMin = Number(m[11]);
    if (tzHour < 0 || tzHour > 23 || tzMin < 0 || tzMin > 59) return null;
    offsetMinutes = sign * (tzHour * 60 + tzMin);
  }

  const ms = frac ? Number(frac.padEnd(3, "0").slice(0, 3)) : 0;

  // Use setUTCFullYear/setUTCHours to avoid Date.UTC remapping years 0–99 to 1900–1999
  const base = new Date(0);
  base.setUTCFullYear(year, month - 1, day);
  base.setUTCHours(hour, minute, second, ms);
  const utcMs = base.getTime() - offsetMinutes * 60_000;
  if (!Number.isFinite(utcMs)) return null;
  const dt = new Date(utcMs);
  if (Number.isNaN(dt.getTime())) return null;
  return dt;
}

export function isConsentTimestampValid(
  rawTs?: string | null,
  maxAgeDays: number = DEFAULT_CONSENT_MAX_AGE_DAYS,
  nowMs: number = Date.now()
): boolean {
  if (!Number.isFinite(maxAgeDays) || maxAgeDays <= 0) return false;
  const parsed = parseConsentTimestamp(rawTs);
  if (!parsed) return false;
  const tsMs = parsed.getTime();
  if (tsMs > nowMs + 60_000) return false;
  if (nowMs - tsMs > maxAgeDays * MS_PER_DAY) return false;
  return true;
}

export interface LiveEligibilityInput {
  liveDialAllowed?: boolean;
  credentialsConfigured?: boolean;
  consentMaxAgeDays?: number;
  lead?: Lead | null;
  targetNumberInput?: string;
  nowMs?: number;
}

export function evaluateLiveEligibility({
  liveDialAllowed,
  credentialsConfigured,
  consentMaxAgeDays = DEFAULT_CONSENT_MAX_AGE_DAYS,
  lead,
  targetNumberInput,
  nowMs = Date.now(),
}: LiveEligibilityInput): { eligible: boolean; label: string } {
  if (!liveDialAllowed) {
    return { eligible: false, label: "Blocked — Live Dial Disabled" };
  }
  if (!credentialsConfigured) {
    return { eligible: false, label: "Blocked — Telecom Credentials Missing" };
  }
  if (!lead) {
    return { eligible: false, label: "Blocked — Consent" };
  }
  if (lead.is_synthetic !== 0) {
    return { eligible: false, label: "Blocked — Synthetic Record" };
  }
  if (lead.suppressed === 1 || lead.do_not_call === 1) {
    return { eligible: false, label: "Blocked — DND" };
  }
  const cSrc = (lead.consent_source || "").trim();
  const cPurp = (lead.consent_purpose || "")
    .trim()
    .toLowerCase()
    .replace(/[\s\-]+/g, "_");
  const tsValid = isConsentTimestampValid(lead.consent_timestamp, consentMaxAgeDays, nowMs);
  if (
    lead.consent_status !== "GRANTED" ||
    !cSrc ||
    !tsValid ||
    !APPROVED_CONSENT_PURPOSES.has(cPurp)
  ) {
    return { eligible: false, label: "Blocked — Consent" };
  }
  if (lead.live_dial_allowed !== 1) {
    return { eligible: false, label: "Blocked — Live Dial Disabled" };
  }
  const storedPhone = normalizeE164(lead.phone_number);
  const storedValid = isStrictE164(storedPhone);
  const hasValidPhone = storedValid || lead.phone_valid_e164 === true;
  if (!hasValidPhone) {
    return { eligible: false, label: "Blocked — Invalid Phone" };
  }
  const typedPhone = normalizeE164(targetNumberInput);
  if (typedPhone && !typedPhone.includes("•") && !typedPhone.includes("*")) {
    if (!isStrictE164(typedPhone)) {
      return { eligible: false, label: "Blocked — Invalid Phone" };
    }
    if (storedValid && typedPhone !== storedPhone) {
      return { eligible: false, label: "Blocked — Number Mismatch" };
    }
  }
  return { eligible: true, label: "Eligible for Live Calling" };
}

export interface LeadKpiSummary {
  totalLeads: number;
  consentGrantedCount: number;
  suppressedOrDndCount: number;
  hotCount: number;
  warmAndCallbackCount: number;
  syntheticPreviewCount: number;
  liveEligibleCount: number;
}

export function computeLeadKpiSummary(
  leads: Lead[],
  options: {
    liveDialAllowed?: boolean;
    credentialsConfigured?: boolean;
    consentMaxAgeDays?: number;
    nowMs?: number;
  } = {}
): LeadKpiSummary {
  let consentGrantedCount = 0;
  let suppressedOrDndCount = 0;
  let hotCount = 0;
  let warmAndCallbackCount = 0;
  let syntheticPreviewCount = 0;
  let liveEligibleCount = 0;

  for (const l of leads) {
    const isDnd = l.suppressed === 1 || l.do_not_call === 1;
    if (isDnd) suppressedOrDndCount++;
    if (l.consent_status === "GRANTED" && !isDnd) consentGrantedCount++;
    if (l.interest_status === "HOT") hotCount++;
    if (
      l.interest_status === "WARM" ||
      l.interest_status === "CALLBACK" ||
      l.lead_status === "CALLBACK"
    ) {
      warmAndCallbackCount++;
    }
    if (l.is_synthetic === 1) syntheticPreviewCount++;
    if (
      evaluateLiveEligibility({
        liveDialAllowed: options.liveDialAllowed,
        credentialsConfigured: options.credentialsConfigured,
        consentMaxAgeDays: options.consentMaxAgeDays,
        lead: l,
        nowMs: options.nowMs,
      }).eligible
    ) {
      liveEligibleCount++;
    }
  }

  return {
    totalLeads: leads.length,
    consentGrantedCount,
    suppressedOrDndCount,
    hotCount,
    warmAndCallbackCount,
    syntheticPreviewCount,
    liveEligibleCount,
  };
}
