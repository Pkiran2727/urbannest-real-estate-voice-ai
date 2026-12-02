import { Link } from "react-router-dom";
import { ArrowUpRight, Phone } from "lucide-react";
import type { CallOutcome } from "@/types/call";
import { formatBudgetRange, formatShortIST } from "@/lib/formatters";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";

export function RecentCalls({ outcomes }: { outcomes: CallOutcome[] }) {
  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-[17px] font-semibold text-[#182230]">Recent Call Activity</h2>
          <p className="text-[12px] text-[#64748B]">Latest recorded outbound calls and outcomes</p>
        </div>
        <Link
          to="/call-studio"
          className="inline-flex items-center gap-1 text-[13px] font-medium text-[#168C83] hover:text-[#183B56]"
        >
          Open Call Studio <ArrowUpRight className="h-4 w-4" />
        </Link>
      </div>

      {outcomes.length === 0 ? (
        <EmptyState
          title="No recorded calls yet"
          description="Start a simulation or live phone call in AI Call Studio to see outcomes here."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left text-[13px]">
            <thead>
              <tr className="border-b border-[#E5EAF0] text-[12px] font-medium text-[#64748B]">
                <th className="pb-2.5 pr-4">Lead</th>
                <th className="pb-2.5 pr-4">Call Time (IST)</th>
                <th className="pb-2.5 pr-4">Language</th>
                <th className="pb-2.5 pr-4">Call Status</th>
                <th className="pb-2.5 pr-4">Interest</th>
                <th className="pb-2.5 pr-4">Location</th>
                <th className="pb-2.5 pr-4">Budget</th>
                <th className="pb-2.5 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5EAF0]">
              {outcomes.slice(0, 8).map((oc) => {
                const isLive = oc.attempt_id.startsWith("LIVE-");
                return (
                  <tr key={oc.attempt_id} className="hover:bg-[#F7F8FA]">
                    <td className="py-3 pr-4">
                      <div className="flex items-center gap-2">
                        <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#183B56]/10 text-[#183B56]">
                          <Phone className="h-3.5 w-3.5" />
                        </span>
                        <div>
                          <div className="font-medium text-[#182230]">
                            {oc.lead_name || oc.lead_id}
                          </div>
                          <div className="text-[11px] text-[#64748B]">
                            {isLive ? "Live PSTN" : "Simulation"} · {oc.attempt_id}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="py-3 pr-4 text-[#64748B]">{formatShortIST(oc.created_at)}</td>
                    <td className="py-3 pr-4 text-[#182230]">{oc.language_used || "Telugu"}</td>
                    <td className="py-3 pr-4">
                      <StatusBadge value={oc.status} />
                    </td>
                    <td className="py-3 pr-4">
                      <LeadStatusBadge status={oc.interest} />
                    </td>
                    <td className="py-3 pr-4 text-[#182230]">
                      {oc.preferred_location || "Open"}
                    </td>
                    <td className="py-3 pr-4 text-[#64748B]">
                      {formatBudgetRange(oc.budget_min, oc.budget_max)}
                    </td>
                    <td className="py-3 text-right">
                      <Link
                        to={`/leads/${encodeURIComponent(oc.lead_id)}`}
                        className="inline-flex items-center gap-1 rounded-lg border border-[#E5EAF0] bg-white px-2.5 py-1 text-[12px] font-medium text-[#183B56] hover:bg-[#F7F8FA]"
                      >
                        View Details
                      </Link>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
