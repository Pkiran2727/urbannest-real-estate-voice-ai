import type { Lead } from "@/types/lead";

export const STRICT_E164_RE = /^\+[1-9]\d{7,14}$/;

// Unambiguous full ISO-8601 timestamp with explicit timezone designator (Z or +/-HH:MM / +/-HHMM).
// Rejects date-only strings and naive timestamps without an explicit timezone offset.
export const ISO_TZ_TIMESTAMP_RE =
  /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?(?:Z|[+-]\d{2}:?\d{2})$/;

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

export function parseConsentTimestamp(rawTs?: string | null): Date | null {
  const s = (rawTs || "").trim();
  if (!s || !ISO_TZ_TIMESTAMP_RE.test(s)) return null;
  const normalized = s.replace(" ", "T").replace(/([+-]\d{2})(\d{2})$/, "$1:$2");
  const dt = new Date(normalized);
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
  if (!isStrictE164(storedPhone)) {
    return { eligible: false, label: "Blocked — Invalid Phone" };
  }
  const typedPhone = normalizeE164(targetNumberInput);
  if (typedPhone) {
    if (!isStrictE164(typedPhone)) {
      return { eligible: false, label: "Blocked — Invalid Phone" };
    }
    if (typedPhone !== storedPhone) {
      return { eligible: false, label: "Blocked — Number Mismatch" };
    }
  }
  return { eligible: true, label: "Eligible for Live Calling" };
}
