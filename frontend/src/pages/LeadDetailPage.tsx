import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, PhoneCall } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { EmptyState } from "@/components/common/EmptyState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { LeadProfile } from "@/components/crm/LeadProfile";
import { LeadTimeline } from "@/components/crm/LeadTimeline";
import { TranscriptMessage } from "@/components/calls/TranscriptMessage";
import { AudioPlayer } from "@/components/calls/AudioPlayer";
import { useLeadDetail } from "@/hooks/useLeadDetail";
import { formatBudgetRange, formatIST } from "@/lib/formatters";
import { cn } from "@/lib/utils";

type DetailTab = "overview" | "history" | "transcripts" | "preferences" | "timeline";

function parseTranscript(raw?: string | null) {
  return (raw || "")
    .split("\n")
    .filter((ln) => ln.trim().length > 0)
    .map((line) => {
      if (line.startsWith("ASSISTANT:")) {
        return { role: "assistant", text: line.slice("ASSISTANT:".length).trim() };
      }
      if (line.startsWith("CUSTOMER:")) {
        return { role: "customer", text: line.slice("CUSTOMER:".length).trim() };
      }
      return { role: "assistant", text: line.trim() };
    });
}

export function LeadDetailPage() {
  const { leadId } = useParams<{ leadId: string }>();
  const navigate = useNavigate();
  const [revealPii, setRevealPii] = useState(false);
  const { data, isLoading, error, refetch } = useLeadDetail(leadId, revealPii);
  const [activeTab, setActiveTab] = useState<DetailTab>("overview");

  if (isLoading) return <LoadingState label="Loading customer profile..." />;
  if (error) return <ErrorState message={(error as Error).message} onRetry={() => refetch()} />;
  if (!data) return <EmptyState title="Lead not found" description="No CRM record matches this Lead ID." />;

  const { lead, outcomes, events } = data;
  const isEligible = lead.consent_status === "GRANTED" && lead.suppressed === 0 && lead.do_not_call === 0;

  const tabs: Array<{ id: DetailTab; label: string }> = [
    { id: "overview", label: "Overview" },
    { id: "history", label: `Call History (${outcomes.length})` },
    { id: "transcripts", label: "Transcripts" },
    { id: "preferences", label: "Customer Preferences" },
    { id: "timeline", label: `Activity Timeline (${events.length})` },
  ];

  return (
    <div>
      <div className="mb-4">
        <Link
          to="/leads"
          className="inline-flex items-center gap-1.5 text-[13px] font-medium text-[#64748B] hover:text-[#182230]"
        >
          <ArrowLeft className="h-4 w-4" /> Back to Leads & CRM
        </Link>
      </div>

      <PageHeader
        title={lead.name}
        subtitle={`Lead ID: ${lead.lead_id} · Created ${formatIST(lead.created_at)}`}
        actions={
          <button
            type="button"
            disabled={!isEligible}
            onClick={() => navigate(`/call-studio?leadId=${encodeURIComponent(lead.lead_id)}`)}
            className="inline-flex items-center gap-2 rounded-lg bg-[#168C83] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#12746C] disabled:cursor-not-allowed disabled:opacity-45"
          >
            <PhoneCall className="h-4 w-4" />
            {isEligible ? "Open in AI Call Studio" : "Blocked by Consent / DND"}
          </button>
        }
      />

      <LeadProfile
        lead={lead}
        revealPhone={revealPii}
        onToggleReveal={() => setRevealPii((v) => !v)}
      />

      {/* Detail Tabs */}
      <div className="mt-6 border-b border-[#E5EAF0]">
        <div className="flex flex-wrap gap-2">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                "border-b-2 px-4 py-2.5 text-[13px] font-medium transition-colors",
                activeTab === tab.id
                  ? "border-[#183B56] text-[#183B56]"
                  : "border-transparent text-[#64748B] hover:text-[#182230]"
              )}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-6">
        {activeTab === "overview" && (
          <div className="rounded-xl border border-[#E5EAF0] bg-white p-5">
            <h3 className="text-[16px] font-semibold text-[#182230]">Qualification Summary</h3>
            <p className="mt-2 text-[14px] text-[#64748B]">
              {outcomes[0]?.summary || "No call outcome summary recorded for this lead yet."}
            </p>
            <div className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-lg bg-[#F7F8FA] p-3">
                <div className="text-[12px] text-[#64748B]">Latest Call Outcome</div>
                <div className="mt-1 font-semibold text-[#182230]">{outcomes[0]?.status || "No calls yet"}</div>
              </div>
              <div className="rounded-lg bg-[#F7F8FA] p-3">
                <div className="text-[12px] text-[#64748B]">Site Visit Requested</div>
                <div className="mt-1 font-semibold text-[#182230]">
                  {outcomes.some((o) => o.site_visit_requested === 1) ? "Yes" : "No"}
                </div>
              </div>
              <div className="rounded-lg bg-[#F7F8FA] p-3">
                <div className="text-[12px] text-[#64748B]">Callback Window</div>
                <div className="mt-1 font-semibold text-[#182230]">
                  {outcomes[0]?.callback_at || lead.follow_up_date || "Not scheduled"}
                </div>
              </div>
            </div>
          </div>
        )}

        {activeTab === "history" && (
          outcomes.length === 0 ? (
            <EmptyState
              title="No call history yet"
              description="Saved call attempts and outcomes for this lead will appear here."
            />
          ) : (
            <div className="space-y-3">
              {outcomes.map((oc) => (
                <div key={oc.attempt_id} className="rounded-xl border border-[#E5EAF0] bg-white p-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <span className="font-mono text-[13px] font-semibold text-[#183B56]">
                        {oc.attempt_id}
                      </span>
                      <span className="ml-2 text-[12px] text-[#64748B]">
                        {formatIST(oc.created_at)} · {oc.language_used || "Telugu"}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge value={oc.status} />
                      <LeadStatusBadge status={oc.interest} />
                    </div>
                  </div>
                  <p className="mt-2 text-[13px] text-[#64748B]">{oc.summary || "No summary recorded."}</p>
                  <AudioPlayer audioPath={oc.audio_path} label="Saved Recording" />
                </div>
              ))}
            </div>
          )
        )}

        {activeTab === "transcripts" && (
          outcomes.length === 0 ? (
            <EmptyState
              title="No transcripts available"
              description="Once a call or simulation runs for this lead, the full conversation transcript will render here."
            />
          ) : (
            <div className="space-y-6">
              {outcomes.map((oc) => {
                const turns = parseTranscript(oc.transcript);
                return (
                  <div key={oc.attempt_id} className="rounded-xl border border-[#E5EAF0] bg-white p-5">
                    <div className="mb-4 flex flex-wrap items-center justify-between gap-2 border-b border-[#E5EAF0] pb-3">
                      <div>
                        <span className="font-semibold text-[#182230]">{oc.attempt_id}</span>
                        <span className="ml-2 text-[12px] text-[#64748B]">{formatIST(oc.created_at)}</span>
                      </div>
                      <LeadStatusBadge status={oc.interest} />
                    </div>
                    {turns.length === 0 ? (
                      <p className="text-[13px] text-[#64748B]">No conversation turns logged for this attempt.</p>
                    ) : (
                      <div className="space-y-3">
                        {turns.map((t, i) => (
                          <TranscriptMessage
                            key={`${oc.attempt_id}-${i}`}
                            role={t.role}
                            text={t.text}
                            customerLabel={lead.name}
                          />
                        ))}
                      </div>
                    )}
                    <AudioPlayer audioPath={oc.audio_path} label="Call Audio" />
                  </div>
                );
              })}
            </div>
          )
        )}

        {activeTab === "preferences" && (
          <div className="rounded-xl border border-[#E5EAF0] bg-white p-5">
            <h3 className="mb-4 text-[16px] font-semibold text-[#182230]">Stored Customer Preferences</h3>
            <dl className="grid grid-cols-1 gap-4 text-[13px] sm:grid-cols-3">
              <div>
                <dt className="text-[12px] text-[#64748B]">Preferred Location</dt>
                <dd className="mt-1 font-medium text-[#182230]">{lead.preferred_location || "Open"}</dd>
              </div>
              <div>
                <dt className="text-[12px] text-[#64748B]">Configuration</dt>
                <dd className="mt-1 font-medium text-[#182230]">{lead.bhk || "Open"}</dd>
              </div>
              <div>
                <dt className="text-[12px] text-[#64748B]">Budget Range</dt>
                <dd className="mt-1 font-medium text-[#182230]">
                  {formatBudgetRange(lead.budget_min, lead.budget_max, lead.budget_range)}
                </dd>
              </div>
              <div>
                <dt className="text-[12px] text-[#64748B]">Interested Project</dt>
                <dd className="mt-1 font-medium text-[#182230]">{lead.project_interest || "Open"}</dd>
              </div>
              <div>
                <dt className="text-[12px] text-[#64748B]">Timeline</dt>
                <dd className="mt-1 font-medium text-[#182230]">{lead.purchase_timeline || "Not shared"}</dd>
              </div>
              <div>
                <dt className="text-[12px] text-[#64748B]">Language</dt>
                <dd className="mt-1 font-medium text-[#182230]">{lead.preferred_language || "Telugu"}</dd>
              </div>
            </dl>
          </div>
        )}

        {activeTab === "timeline" && <LeadTimeline events={events} />}
      </div>
    </div>
  );
}
