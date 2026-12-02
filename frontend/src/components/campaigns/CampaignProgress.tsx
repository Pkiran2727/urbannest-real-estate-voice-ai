import type { CampaignRunResponse } from "@/types/api";
import { StatusBadge } from "@/components/common/StatusBadge";

interface CampaignProgressProps {
  campaignName: string;
  isRunning: boolean;
  result: CampaignRunResponse | null;
}

export function CampaignProgress({ campaignName, isRunning, result }: CampaignProgressProps) {
  const items = result?.results || [];
  const completed = items.filter((r) => !r.error && r.status !== "FAILED").length;
  const failed = items.filter((r) => Boolean(r.error) || r.status === "FAILED").length;
  const skipped = items.filter((r) => r.eligible === false).length;

  const statusLabel = isRunning
    ? "In Progress"
    : result?.campaign_completed
    ? "Completed"
    : "Ready";

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-[17px] font-semibold text-[#182230]">Campaign Execution</h2>
          <p className="text-[12px] text-[#64748B]">{campaignName || "Awaiting configuration"}</p>
        </div>
        <StatusBadge value={statusLabel === "Completed" ? "COMPLETED" : statusLabel === "In Progress" ? "Configured" : "Not Configured"} />
      </div>

      {/* Progress bar */}
      <div className="mt-4 h-2.5 w-full overflow-hidden rounded-full bg-[#F1F5F9]">
        <div
          className={`h-full rounded-full transition-all ${
            isRunning ? "w-2/3 animate-pulse bg-[#168C83]" : result ? "w-full bg-[#16845B]" : "w-0"
          }`}
        />
      </div>

      <div className="mt-4 grid grid-cols-3 gap-3 text-center">
        <div className="rounded-lg bg-[#F7F8FA] p-3">
          <div className="text-[11px] text-[#64748B]">Completed</div>
          <div className="mt-1 text-[20px] font-semibold text-[#16845B]">{completed}</div>
        </div>
        <div className="rounded-lg bg-[#F7F8FA] p-3">
          <div className="text-[11px] text-[#64748B]">Failed</div>
          <div className="mt-1 text-[20px] font-semibold text-[#C94A4A]">{failed}</div>
        </div>
        <div className="rounded-lg bg-[#F7F8FA] p-3">
          <div className="text-[11px] text-[#64748B]">Skipped</div>
          <div className="mt-1 text-[20px] font-semibold text-[#64748B]">{skipped}</div>
        </div>
      </div>
    </div>
  );
}
