import { cn } from "@/lib/utils";

const INTEREST_STYLES: Record<string, string> = {
  HOT: "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  WARM: "bg-[#FFFBEB] text-[#D99224] border-[#FDE68A]",
  COLD: "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  CALLBACK: "bg-[#EFF6FF] text-[#4779B8] border-[#BFDBFE]",
  DO_NOT_CALL: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  NOT_INTERESTED: "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  HUMAN_HANDOFF: "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]",
  UNKNOWN: "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  NOT_ASSESSED: "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
};

export function LeadStatusBadge({ status }: { status?: string | null }) {
  const key = (status || "UNKNOWN").toUpperCase();
  const cls = INTEREST_STYLES[key] || INTEREST_STYLES.UNKNOWN;
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide",
        cls
      )}
    >
      {key.replace(/_/g, " ")}
    </span>
  );
}
