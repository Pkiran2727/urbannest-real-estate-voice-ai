import { cn } from "@/lib/utils";

const STATUS_VARIANTS: Record<string, string> = {
  Connected: "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  Available: "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  "Live Mode": "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  "Live Dial Enabled": "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  Configured: "bg-[#EFF6FF] text-[#4779B8] border-[#BFDBFE]",
  "Simulation Mode": "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]",
  Disconnected: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Not Configured": "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  Unavailable: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Eligible for Simulation": "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  "Eligible for Live Calling": "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  "Blocked — Consent": "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Blocked — DND": "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Blocked — Synthetic Record": "bg-[#FFFBEB] text-[#B45309] border-[#FDE68A]",
  "Blocked — Live Dial Disabled": "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  "Blocked — Telecom Credentials Missing": "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Blocked — Invalid Phone": "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  "Blocked — Number Mismatch": "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  GRANTED: "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  WITHDRAWN: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  COMPLETED: "bg-[#ECFDF5] text-[#16845B] border-[#A7F3D0]",
  CALLBACK: "bg-[#EFF6FF] text-[#4779B8] border-[#BFDBFE]",
  DO_NOT_CALL: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
  NOT_INTERESTED: "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]",
  HUMAN_HANDOFF: "bg-[#FFFBEB] text-[#D99224] border-[#FDE68A]",
  FAILED: "bg-[#FEF2F2] text-[#C94A4A] border-[#FECACA]",
};

export function StatusBadge({ value, className }: { value: string; className?: string }) {
  const style = STATUS_VARIANTS[value] || "bg-[#F1F5F9] text-[#64748B] border-[#E2E8F0]";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide",
        style,
        className
      )}
    >
      {value}
    </span>
  );
}
