import { Eye, EyeOff, ShieldAlert, ShieldCheck } from "lucide-react";
import type { Lead } from "@/types/lead";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LeadStatusBadge } from "./LeadStatusBadge";
import { formatBudgetRange, formatIST, maskPhoneNumber } from "@/lib/formatters";

export function LeadProfile({
  lead,
  revealPhone = false,
  onToggleReveal,
}: {
  lead: Lead;
  revealPhone?: boolean;
  onToggleReveal?: () => void;
}) {
  const isBlocked = lead.suppressed === 1 || lead.do_not_call === 1 || lead.consent_status !== "GRANTED";

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {/* Left Column: Contact & Property Requirements */}
      <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-[18px] font-semibold text-[#182230]">{lead.name}</h2>
            <p className="font-mono text-[12px] text-[#64748B]">{lead.lead_id}</p>
          </div>
          {isBlocked ? (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#FECACA] bg-[#FEF2F2] px-3 py-1 text-[12px] font-semibold text-[#C94A4A]">
              <ShieldAlert className="h-3.5 w-3.5" /> Blocked / DND
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 rounded-full border border-[#A7F3D0] bg-[#ECFDF5] px-3 py-1 text-[12px] font-semibold text-[#16845B]">
              <ShieldCheck className="h-3.5 w-3.5" /> Eligible
            </span>
          )}
        </div>

        <dl className="grid grid-cols-1 gap-3 text-[13px] sm:grid-cols-2">
          <div>
            <dt className="text-[12px] text-[#64748B]">Phone Number</dt>
            <dd className="mt-0.5 flex items-center gap-2 font-medium text-[#182230]">
              <span>{revealPhone ? lead.phone_number : maskPhoneNumber(lead.phone_number)}</span>
              {!isBlocked && onToggleReveal && (
                <button
                  type="button"
                  onClick={onToggleReveal}
                  aria-label="Toggle phone visibility"
                  className="text-[#5B616E] hover:text-[#141619]"
                >
                  {revealPhone ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
                </button>
              )}
            </dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Email</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.email || "Not provided"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Preferred Location</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.preferred_location || "Open"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Project Interest</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.project_interest || "Open"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Budget</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">
              {formatBudgetRange(lead.budget_min, lead.budget_max, lead.budget_range)}
            </dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">BHK Configuration</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.bhk || "Open"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Purchase Timeline</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.purchase_timeline || "Not specified"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Preferred Language</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.preferred_language || "Telugu"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Consent Status</dt>
            <dd className="mt-1"><StatusBadge value={lead.consent_status} /></dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Suppression / DND</dt>
            <dd className="mt-1">
              <StatusBadge value={lead.suppressed === 1 || lead.do_not_call === 1 ? "DO_NOT_CALL" : "GRANTED"} />
            </dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Lead Source</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.lead_source || "CRM Import"}</dd>
          </div>
        </dl>
      </div>

      {/* Right Column: Qualification & Call Telemetry */}
      <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
        <h3 className="mb-4 text-[16px] font-semibold text-[#182230]">Qualification & Call Status</h3>
        <dl className="grid grid-cols-1 gap-4 text-[13px] sm:grid-cols-2">
          <div>
            <dt className="text-[12px] text-[#64748B]">Interest Classification</dt>
            <dd className="mt-1"><LeadStatusBadge status={lead.interest_status} /></dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Lead Status</dt>
            <dd className="mt-1"><StatusBadge value={lead.lead_status} /></dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Call Attempts</dt>
            <dd className="mt-0.5 text-[18px] font-semibold text-[#182230]">{lead.call_attempts ?? 0}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Last Call</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{formatIST(lead.last_call_at)}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Next Follow-Up Date</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.follow_up_date || "Not scheduled"}</dd>
          </div>
          <div>
            <dt className="text-[12px] text-[#64748B]">Consent Source</dt>
            <dd className="mt-0.5 font-medium text-[#182230]">{lead.consent_source || "—"}</dd>
          </div>
        </dl>
        {lead.notes && (
          <div className="mt-4 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] p-3 text-[12px] text-[#64748B]">
            <span className="font-semibold text-[#182230]">Notes:</span> {lead.notes}
          </div>
        )}
      </div>
    </div>
  );
}
