import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { StatusBadge } from "@/components/common/StatusBadge";
import { formatBudgetRange } from "@/lib/formatters";

export interface QualificationSnapshot {
  language?: string | null;
  interest?: string | null;
  location?: string | null;
  bhk?: string | null;
  budgetMin?: number | null;
  budgetMax?: number | null;
  timeline?: string | null;
  projectName?: string | null;
  siteVisitRequested?: boolean;
  callbackAt?: string | null;
  humanHandoff?: boolean;
  status?: string | null;
}

export function QualificationPanel({ data }: { data: QualificationSnapshot }) {
  const [mobileExpanded, setMobileExpanded] = useState(true);

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <button
        type="button"
        onClick={() => setMobileExpanded((v) => !v)}
        className="flex w-full items-center justify-between border-b border-[#E5EAF0] px-4 py-3.5 text-left lg:cursor-default"
      >
        <h2 className="text-[15px] font-semibold text-[#182230]">Customer Qualification</h2>
        <span className="lg:hidden text-[#64748B]">
          {mobileExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </span>
      </button>

      <div className={`${mobileExpanded ? "block" : "hidden"} lg:block p-4 space-y-3 text-[13px]`}>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Interest Score</span>
          <LeadStatusBadge status={data.interest || "UNKNOWN"} />
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Call Status</span>
          <StatusBadge value={data.status || "NOT_STARTED"} />
        </div>
        <div className="flex items-center justify-between border-t border-[#E5EAF0] pt-3">
          <span className="text-[#64748B]">Detected Language</span>
          <span className="font-medium text-[#182230]">{data.language || "Telugu"}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Preferred Location</span>
          <span className="font-medium text-[#182230]">{data.location || "Open"}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Configuration</span>
          <span className="font-medium text-[#182230]">{data.bhk || "Open"}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Budget</span>
          <span className="font-medium text-[#182230]">
            {formatBudgetRange(data.budgetMin, data.budgetMax)}
          </span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Interested Project</span>
          <span className="font-medium text-[#182230]">{data.projectName || "Open"}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Purchase Timeline</span>
          <span className="font-medium text-[#182230]">{data.timeline || "Not shared"}</span>
        </div>
        <div className="flex items-center justify-between border-t border-[#E5EAF0] pt-3">
          <span className="text-[#64748B]">Site Visit Request</span>
          <StatusBadge value={data.siteVisitRequested ? "COMPLETED" : "NOT_INTERESTED"} />
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Callback Request</span>
          <span className="font-medium text-[#182230]">{data.callbackAt || "None"}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Human Handoff</span>
          <span className="font-medium text-[#182230]">{data.humanHandoff ? "Required" : "No"}</span>
        </div>
      </div>
    </div>
  );
}
