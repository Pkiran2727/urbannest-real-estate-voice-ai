import { Link } from "react-router-dom";
import { ArrowUpRight } from "lucide-react";
import type { CallOutcome } from "@/types/call";
import { formatBudgetRange, formatShortIST } from "@/lib/formatters";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";
import { Panel, PanelHeader } from "@/components/ui/primitives";

export function RecentCalls({ outcomes }: { outcomes: CallOutcome[] }) {
  return (
    <Panel>
      <PanelHeader
        title="Recent Call Activity"
        subtitle="Latest recorded outbound calls and qualification outcomes"
        action={
          <Link
            to="/call-studio"
            className="inline-flex items-center gap-1 text-[12px] font-medium text-[#0F5C4D] hover:underline"
          >
            Open Call Studio <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        }
      />

      {outcomes.length === 0 ? (
        <div className="p-5">
          <EmptyState
            title="No recorded calls yet"
            description="Start a simulation or authorized call in Call Studio to see outcomes here."
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[12px]">
            <thead>
              <tr className="border-b border-[#E7E5E0] bg-[#FAF9F6] text-[11px] font-medium text-[#5B616E]">
                <th className="px-4 py-2.5">Lead</th>
                <th className="px-2.5 py-2.5 whitespace-nowrap">Time (IST)</th>
                <th className="px-2.5 py-2.5 hidden sm:table-cell">Language</th>
                <th className="px-2.5 py-2.5">Status</th>
                <th className="px-2.5 py-2.5">Interest</th>
                <th className="px-2.5 py-2.5 hidden 2xl:table-cell">Budget</th>
                <th className="px-4 py-2.5 text-right">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E7E5E0]">
              {outcomes.slice(0, 8).map((oc) => {
                const isLive = oc.attempt_id.startsWith("LIVE-");
                return (
                  <tr key={oc.attempt_id} className="hover:bg-[#FAF9F6]">
                    <td className="px-4 py-3 max-w-[165px]">
                      <div className="truncate font-medium text-[#141619]">
                        {oc.lead_name || oc.lead_id}
                      </div>
                      <div className="truncate text-[11px] text-[#8A909B]">
                        {isLive ? "Live PSTN" : "Simulation"} · {oc.preferred_location || "Open"}
                      </div>
                    </td>
                    <td className="px-2.5 py-3 whitespace-nowrap tabular-nums text-[#5B616E]">
                      {formatShortIST(oc.created_at)}
                    </td>
                    <td className="px-2.5 py-3 hidden sm:table-cell text-[#141619]">
                      {oc.language_used || "Telugu"}
                    </td>
                    <td className="px-2.5 py-3">
                      <StatusBadge value={oc.status} />
                    </td>
                    <td className="px-2.5 py-3">
                      <LeadStatusBadge status={oc.interest} />
                    </td>
                    <td className="px-2.5 py-3 hidden 2xl:table-cell whitespace-nowrap tabular-nums text-[#5B616E]">
                      {formatBudgetRange(oc.budget_min, oc.budget_max)}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <Link
                        to={`/leads/${encodeURIComponent(oc.lead_id)}`}
                        className="inline-flex items-center rounded-[6px] border border-[#E7E5E0] bg-white px-2.5 py-1 text-[11px] font-medium text-[#141619] hover:bg-[#F3F2EE]"
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}
