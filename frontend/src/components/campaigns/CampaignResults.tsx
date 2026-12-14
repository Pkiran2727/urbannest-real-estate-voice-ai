import type { CampaignResultItem } from "@/types/api";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";

export function CampaignResults({ results }: { results: CampaignResultItem[] }) {
  if (results.length === 0) {
    return (
      <EmptyState
        title="No campaign results yet"
        description="Configure a synthetic campaign on the left and confirm execution to inspect results."
      />
    );
  }

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <h3 className="mb-3 text-[16px] font-semibold text-[#182230]">Campaign Results</h3>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[640px] text-left text-[13px]">
          <thead>
            <tr className="border-b border-[#E5EAF0] text-[12px] font-medium text-[#64748B]">
              <th className="pb-2.5 pr-4">Lead ID</th>
              <th className="pb-2.5 pr-4">Outcome</th>
              <th className="pb-2.5 pr-4">Interest</th>
              <th className="pb-2.5">Summary / Error</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E5EAF0]">
            {results.map((r) => (
              <tr key={r.lead_id}>
                <td className="py-3 pr-4 font-mono text-[12px] text-[#183B56]">{r.lead_id}</td>
                <td className="py-3 pr-4"><StatusBadge value={r.status} /></td>
                <td className="py-3 pr-4"><LeadStatusBadge status={r.interest} /></td>
                <td className="py-3 text-[#64748B]">{r.error || r.summary || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
