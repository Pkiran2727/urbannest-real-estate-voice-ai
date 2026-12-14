import { RefreshCw } from "lucide-react";
import { StatusBadge } from "@/components/common/StatusBadge";

interface CallStatusProps {
  sessionLabel: string;
  customerName?: string;
  language?: string;
  timestamp?: string;
  isLivePolling?: boolean;
  onRefresh?: () => void;
}

export function CallStatus({
  sessionLabel,
  customerName,
  language,
  timestamp,
  isLivePolling,
  onRefresh,
}: CallStatusProps) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#E5EAF0] bg-white px-5 py-3.5">
      <div>
        <div className="flex items-center gap-2.5">
          <h2 className="text-[15px] font-semibold text-[#182230]">AI Voice Session</h2>
          <StatusBadge value={sessionLabel} />
          {isLivePolling && (
            <span className="inline-flex items-center gap-1.5 text-[11px] font-medium text-[#168C83]">
              <span className="h-2 w-2 animate-pulse rounded-full bg-[#168C83]" />
              Live Polling (3s)
            </span>
          )}
        </div>
        <div className="mt-0.5 text-[12px] text-[#64748B]">
          {customerName ? `Customer: ${customerName}` : "Select an eligible lead"}
          {language ? ` · Language: ${language}` : ""}
          {timestamp ? ` · ${timestamp}` : ""}
        </div>
      </div>

      {onRefresh && (
        <button
          type="button"
          onClick={onRefresh}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5 text-[12px] font-medium text-[#182230] hover:bg-[#EEF2F6]"
        >
          <RefreshCw className="h-3.5 w-3.5" />
          Refresh Transcript
        </button>
      )}
    </div>
  );
}
