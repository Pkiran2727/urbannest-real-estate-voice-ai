import type { AuditResponse } from "@/types/api";
import { formatShortIST } from "@/lib/formatters";
import { EmptyState } from "@/components/common/EmptyState";
import { Panel, PanelHeader } from "@/components/ui/primitives";

function redactProviderSid(details: string): string {
  return (details || "").replace(/(CA[a-f0-9]{4})[a-f0-9]{10,}/gi, "$1••••");
}

export function ActivityFeed({ audit }: { audit?: AuditResponse }) {
  const events = audit?.events || [];

  return (
    <Panel className="h-full">
      <PanelHeader
        title="Audit Activity"
        subtitle="Recorded CRM events, qualifications, and opt-outs"
      />
      {events.length === 0 ? (
        <div className="p-5">
          <EmptyState
            title="No activity recorded"
            description="Events from lead ingestion, calls, callbacks, and opt-outs appear here."
          />
        </div>
      ) : (
        <div className="divide-y divide-[#E7E5E0]">
          {events.slice(0, 7).map((ev) => (
            <div key={ev.event_id} className="px-5 py-3">
              <div className="flex items-center justify-between gap-2">
                <span className="truncate text-[12px] font-medium text-[#141619]">
                  {ev.event_type.replace(/_/g, " ")}
                </span>
                <span className="shrink-0 tabular-nums text-[11px] text-[#8A909B]">
                  {formatShortIST(ev.created_at)}
                </span>
              </div>
              <p className="mt-0.5 break-words text-[11px] text-[#5B616E] line-clamp-2">
                <span className="font-medium text-[#0F5C4D]">{ev.lead_id}</span> ·{" "}
                {redactProviderSid(ev.details)}
              </p>
            </div>
          ))}
        </div>
      )}
    </Panel>
  );
}
