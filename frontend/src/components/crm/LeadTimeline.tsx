import { Activity } from "lucide-react";
import type { LeadEvent } from "@/types/lead";
import { formatIST } from "@/lib/formatters";
import { EmptyState } from "@/components/common/EmptyState";

export function LeadTimeline({ events }: { events: LeadEvent[] }) {
  if (events.length === 0) {
    return (
      <EmptyState
        title="No activity timeline yet"
        description="Events for this lead will appear once calls or CRM updates are logged."
      />
    );
  }

  return (
    <div className="space-y-3 rounded-xl border border-[#E5EAF0] bg-white p-5">
      {events.map((ev) => (
        <div key={ev.event_id} className="flex items-start gap-3 border-b border-[#E5EAF0] pb-3 last:border-b-0 last:pb-0">
          <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#183B56]/10 text-[#183B56]">
            <Activity className="h-3.5 w-3.5" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-[13px] font-semibold text-[#182230]">
                {ev.event_type.replace(/_/g, " ")}
              </span>
              <span className="text-[12px] text-[#64748B]">{formatIST(ev.created_at)}</span>
            </div>
            <p className="mt-0.5 text-[13px] text-[#64748B]">{ev.details}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
