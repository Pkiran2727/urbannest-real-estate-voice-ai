import { useNavigate } from "react-router-dom";
import { ArrowUpDown, ChevronRight } from "lucide-react";
import type { Lead } from "@/types/lead";
import { LeadStatusBadge } from "./LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";
import { Button, Panel } from "@/components/ui/primitives";
import { formatBudgetRange, formatShortIST, maskPhoneNumber } from "@/lib/formatters";

export type LeadSortField = "name" | "consent" | "interest" | "activity";
export type SortDir = "asc" | "desc";

interface LeadsTableProps {
  leads: Lead[];
  page: number;
  pageSize: number;
  onPageChange: (page: number) => void;
  sortField: LeadSortField;
  sortDir: SortDir;
  onSort: (field: LeadSortField) => void;
}

export function LeadsTable({
  leads,
  page,
  pageSize,
  onPageChange,
  sortField,
  onSort,
}: LeadsTableProps) {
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

  const SortBtn = ({ field, label }: { field: LeadSortField; label: string }) => (
    <button
      type="button"
      onClick={() => onSort(field)}
      className={`inline-flex items-center gap-1 font-medium hover:text-[#141619] ${
        sortField === field ? "text-[#141619]" : "text-[#5B616E]"
      }`}
    >
      {label}
      <ArrowUpDown className="h-3 w-3 opacity-60" />
    </button>
  );

  return (
    <Panel>
      {/* Desktop Table */}
      <div className="hidden md:block overflow-x-auto">
        <table className="w-full text-left text-[13px]">
          <thead>
            <tr className="border-b border-[#E7E5E0] bg-[#FAF9F6] text-[11px] font-medium text-[#5B616E]">
              <th className="px-4 py-3">
                <SortBtn field="name" label="Customer" />
              </th>
              <th className="px-3 py-3">Requirement & Budget</th>
              <th className="px-3 py-3">Language</th>
              <th className="px-3 py-3">
                <SortBtn field="consent" label="Consent & Record" />
              </th>
              <th className="px-3 py-3">
                <SortBtn field="interest" label="Interest" />
              </th>
              <th className="px-3 py-3">
                <SortBtn field="activity" label="Last Activity" />
              </th>
              <th className="px-4 py-3 text-right">Profile</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#E7E5E0]">
            {visible.map((lead) => {
              const isDnd = lead.suppressed === 1 || lead.do_not_call === 1;
              return (
                <tr
                  key={lead.lead_id}
                  onClick={() => navigate(`/leads/${encodeURIComponent(lead.lead_id)}`)}
                  className="cursor-pointer transition-colors hover:bg-[#FAF9F6]"
                >
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-[#141619]">{lead.name}</span>
                      <span
                        className={`rounded px-1.5 py-0.5 text-[10px] font-medium ${
                          lead.is_synthetic === 1
                            ? "bg-[#FEF7EC] text-[#9A5B13]"
                            : "bg-[#ECF5F3] text-[#0F5C4D]"
                        }`}
                      >
                        {lead.is_synthetic === 1 ? "Synthetic" : "Real"}
                      </span>
                    </div>
                    <div className="mt-0.5 font-mono text-[11px] text-[#8A909B]">
                      {lead.lead_id} · {maskPhoneNumber(lead.phone_number)}
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <div className="text-[12px] font-medium text-[#141619]">
                      {lead.project_interest || "Open"} · {lead.preferred_location || "Any"}
                    </div>
                    <div className="mt-0.5 text-[11px] text-[#5B616E] tabular-nums">
                      {lead.bhk || "Open"} · {formatBudgetRange(lead.budget_min, lead.budget_max, lead.budget_range)}
                    </div>
                  </td>
                  <td className="px-3 py-3 text-[12px] text-[#5B616E] whitespace-nowrap">
                    {lead.preferred_language || "Telugu"}
                  </td>
                  <td className="px-3 py-3">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge value={isDnd ? "WITHDRAWN" : lead.consent_status} />
                      {isDnd && <span className="text-[10px] font-medium text-[#B42318]">DND</span>}
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <LeadStatusBadge status={lead.interest_status} />
                  </td>
                  <td className="px-3 py-3 text-[12px] text-[#5B616E] whitespace-nowrap tabular-nums">
                    {formatShortIST(lead.last_call_at || lead.updated_at)}
                  </td>
                  <td className="px-4 py-3 text-right whitespace-nowrap">
                    <span className="inline-flex items-center gap-0.5 text-[12px] font-medium text-[#0F5C4D]">
                      View <ChevronRight className="h-3.5 w-3.5" />
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Mobile Card List */}
      <div className="divide-y divide-[#E7E5E0] md:hidden">
        {visible.map((lead) => {
          const isDnd = lead.suppressed === 1 || lead.do_not_call === 1;
          return (
            <button
              key={lead.lead_id}
              type="button"
              onClick={() => navigate(`/leads/${encodeURIComponent(lead.lead_id)}`)}
              className="flex w-full flex-col gap-2 px-4 py-3.5 text-left hover:bg-[#FAF9F6]"
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="text-[14px] font-medium text-[#141619]">{lead.name}</div>
                  <div className="font-mono text-[11px] text-[#8A909B]">
                    {lead.lead_id} · {maskPhoneNumber(lead.phone_number)}
                  </div>
                </div>
                <LeadStatusBadge status={lead.interest_status} />
              </div>
              <div className="text-[12px] text-[#5B616E]">
                {lead.project_interest || "Open"} · {lead.preferred_location || "Any"} ·{" "}
                {formatBudgetRange(lead.budget_min, lead.budget_max, lead.budget_range)}
              </div>
              <div className="flex items-center justify-between pt-1">
                <div className="flex items-center gap-1.5">
                  <StatusBadge value={isDnd ? "WITHDRAWN" : lead.consent_status} />
                  <span className="text-[10px] text-[#8A909B]">
                    {lead.is_synthetic === 1 ? "Synthetic" : "Real"}
                  </span>
                </div>
                <span className="text-[11px] text-[#8A909B] tabular-nums">
                  {formatShortIST(lead.last_call_at || lead.updated_at)}
                </span>
              </div>
            </button>
          );
        })}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between border-t border-[#E7E5E0] px-4 py-3 text-[12px] text-[#5B616E]">
        <span className="tabular-nums">
          Showing {start + 1}–{Math.min(start + pageSize, leads.length)} of {leads.length} leads
        </span>
        <div className="flex items-center gap-2">
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={safePage <= 1}
            onClick={() => onPageChange(safePage - 1)}
          >
            Previous
          </Button>
          <span className="tabular-nums text-[12px] font-medium text-[#141619]">
            {safePage} / {totalPages}
          </span>
          <Button
            type="button"
            size="sm"
            variant="secondary"
            disabled={safePage >= totalPages}
            onClick={() => onPageChange(safePage + 1)}
          >
            Next
          </Button>
        </div>
      </div>
    </Panel>
  );
}
