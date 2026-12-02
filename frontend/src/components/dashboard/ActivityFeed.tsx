import { Activity } from "lucide-react";
import type { AuditResponse } from "@/types/api";
import { formatShortIST } from "@/lib/formatters";
import { EmptyState } from "@/components/common/EmptyState";

export function ActivityFeed({ audit }: { audit?: AuditResponse }) {
  const events = audit?.events || [];

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="mb-4">
        <h2 className="text-[17px] font-semibold text-[#182230]">Recent Activity</h2>
        <p className="text-[12px] text-[#64748B]">Recorded CRM events, qualifications, and opt-outs</p>
      </div>

      {events.length === 0 ? (
        <EmptyState
          title="No activity recorded"
          description="Events from lead ingestion, calls, callbacks, and opt-outs appear here."
        />
      ) : (
        <div className="space-y-3">
          {events.slice(0, 8).map((ev) => (
            <div key={ev.event_id} className="flex items-start gap-3 border-b border-[#E5EAF0] pb-3 last:border-b-0 last:pb-0">
              <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#168C83]/10 text-[#168C83]">
                <Activity className="h-3.5 w-3.5" />
              </div>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[13px] font-medium text-[#182230]">
                    {ev.event_type.replace(/_/g, " ")}
                  </span>
                  <span className="text-[11px] text-[#64748B]">{formatShortIST(ev.created_at)}</span>
                </div>
                <p className="mt-0.5 text-[12px] text-[#64748B]">
                  <span className="font-medium text-[#183B56]">{ev.lead_id}</span> · {ev.details}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
