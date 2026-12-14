import { cn } from "@/lib/utils";

const STATUS_VARIANTS: Record<string, string> = {
  Connected: "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  Available: "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  "Live Mode": "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  "Live Dial Enabled": "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  Configured: "bg-[#EFF6FF] text-[#1D4ED8] border-[#C7DDFC]",
  "Simulation Mode": "bg-[#FEF7EC] text-[#9A5B13] border-[#F5DEC0]",
  Disconnected: "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Not Configured": "bg-[#F3F2EE] text-[#5B616E] border-[#E7E5E0]",
  Unavailable: "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Eligible for Simulation": "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  "Eligible for Live Calling": "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  "Blocked — Consent": "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Blocked — DND": "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Blocked — Synthetic Record": "bg-[#FEF7EC] text-[#9A5B13] border-[#F5DEC0]",
  "Blocked — Live Dial Disabled": "bg-[#F3F2EE] text-[#5B616E] border-[#E7E5E0]",
  "Blocked — Telecom Credentials Missing": "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Blocked — Invalid Phone": "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  "Blocked — Number Mismatch": "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  GRANTED: "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  WITHDRAWN: "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  COMPLETED: "bg-[#ECF7F2] text-[#146C43] border-[#BFE5D3]",
  CALLBACK: "bg-[#EFF6FF] text-[#1D4ED8] border-[#C7DDFC]",
  DO_NOT_CALL: "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
  NOT_INTERESTED: "bg-[#F3F2EE] text-[#5B616E] border-[#E7E5E0]",
  HUMAN_HANDOFF: "bg-[#FEF7EC] text-[#9A5B13] border-[#F5DEC0]",
  FAILED: "bg-[#FDF2F2] text-[#B42318] border-[#F5C7C4]",
};

export function StatusBadge({ value, className }: { value: string; className?: string }) {
  const style = STATUS_VARIANTS[value] || "bg-[#F3F2EE] text-[#5B616E] border-[#E7E5E0]";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium tracking-wide whitespace-nowrap",
        style,
        className
      )}
    >
      {value}
    </span>
  );
}
