import { useNavigate } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import type { Lead } from "@/types/lead";
import { LeadStatusBadge } from "./LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";
import { formatBudgetRange, formatShortIST, maskPhoneNumber } from "@/lib/formatters";

interface LeadsTableProps {
  leads: Lead[];
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
}

export function LeadsTable({ leads, page, pageSize, onPageChange }: LeadsTableProps) {
  const navigate = useNavigate();

  if (leads.length === 0) {
    return (
      <EmptyState
        title="No matching leads found"
        description="Adjust your search term or filters to view CRM leads."
      />
    );
  }

  const totalPages = Math.max(1, Math.ceil(leads.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const start = (safePage - 1) * pageSize;
  const visible = leads.slice(start, start + pageSize);

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="overflow-x-auto">
        <table className="w-full min-w-[980px] text-left text-[13px]">
          <thead>
            <tr className="border-b border-[#E5EAF0] bg-[#F7F8FA] text-[12px] font-medium text-[#64748B]">
              <th className="px-4 py-3">Customer Name</th>
              <th className="px-4 py-3">Lead ID</th>
              <th className="px-4 py-3">Location</th>
              <th className="px-4 py-3">Property Interest</th>
              <th className="px-4 py-3">Budget</th>
              <th className="px-4 py-3">BHK</th>
              <th className="px-4 py-3">Language</th>
              <th className="px-4 py-3">Consent</th>
              <th className="px-4 py-3">Interest</th>
              <th className="px-4 py-3">Last Activity</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E5EAF0]">
            {visible.map((lead) => (
              <tr
                key={lead.lead_id}
                onClick={() => navigate(`/leads/${encodeURIComponent(lead.lead_id)}`)}
                className="cursor-pointer transition-colors hover:bg-[#F7F8FA]"
              >
                <td className="px-4 py-3">
                  <div className="font-medium text-[#182230]">{lead.name}</div>
                  <div className="text-[11px] text-[#64748B]">
                    {maskPhoneNumber(lead.phone_number)}
                  </div>
                </td>
                <td className="px-4 py-3 font-mono text-[12px] text-[#183B56]">
                  {lead.lead_id}
                </td>
                <td className="px-4 py-3 text-[#182230]">
                  {lead.preferred_location || "Open"}
                </td>
                <td className="px-4 py-3 text-[#182230]">
                  {lead.project_interest || "Open"}
                </td>
                <td className="px-4 py-3 text-[#64748B]">
                  {formatBudgetRange(lead.budget_min, lead.budget_max, lead.budget_range)}
                </td>
                <td className="px-4 py-3 text-[#182230]">{lead.bhk || "Open"}</td>
                <td className="px-4 py-3 text-[#64748B]">
                  {lead.preferred_language || "Telugu"}
                </td>
                <td className="px-4 py-3">
                  <StatusBadge value={lead.suppressed === 1 ? "WITHDRAWN" : lead.consent_status} />
                </td>
                <td className="px-4 py-3">
                  <LeadStatusBadge status={lead.interest_status} />
                </td>
                <td className="px-4 py-3 text-[12px] text-[#64748B]">
                  {formatShortIST(lead.last_call_at || lead.updated_at)}
                </td>
                <td className="px-4 py-3 text-right">
                  <span className="inline-flex items-center gap-1 text-[12px] font-medium text-[#168C83]">
                    Profile <ChevronRight className="h-3.5 w-3.5" />
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E5EAF0] px-4 py-3 text-[12px] text-[#64748B]">
        <span>
          Showing {start + 1}–{Math.min(start + pageSize, leads.length)} of {leads.length} leads
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={safePage <= 1}
            onClick={() => onPageChange(safePage - 1)}
            className="rounded-lg border border-[#E5EAF0] bg-white px-3 py-1 font-medium text-[#182230] disabled:opacity-40 hover:bg-[#F7F8FA]"
          >
            Previous
          </button>
          <span>
            Page {safePage} of {totalPages}
          </span>
          <button
            type="button"
            disabled={safePage >= totalPages}
            onClick={() => onPageChange(safePage + 1)}
            className="rounded-lg border border-[#E5EAF0] bg-white px-3 py-1 font-medium text-[#182230] disabled:opacity-40 hover:bg-[#F7F8FA]"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
