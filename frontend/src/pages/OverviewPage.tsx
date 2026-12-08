import { Link } from "react-router-dom";
import { ArrowUpRight, Compass, PhoneCall } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { LeadPipelineChart } from "@/components/dashboard/LeadPipelineChart";
import { RecentCalls } from "@/components/dashboard/RecentCalls";
import { SystemHealth } from "@/components/dashboard/SystemHealth";
import { ActivityFeed } from "@/components/dashboard/ActivityFeed";
import { Panel, PanelHeader } from "@/components/ui/primitives";
import { useLeads } from "@/hooks/useLeads";
import { useOutcomes } from "@/hooks/useLiveCalls";
import { useAuditLogs } from "@/hooks/useScenarios";
import { useProjects } from "@/hooks/useProjects";
import { useSystemHealth, useSystemStatus } from "@/hooks/useSystemHealth";

export function OverviewPage() {
  const { data: leads = [], isLoading: leadsLoading, error: leadsErr, refetch: refetchLeads } = useLeads();
  const { data: outcomes = [], isLoading: outcomesLoading } = useOutcomes(20);
  const { data: projects = [] } = useProjects();
  const { data: audit } = useAuditLogs(15);
  const { data: health } = useSystemHealth();
  const { data: sysStatus, isError: sysErr } = useSystemStatus();

  const totalLeads = leads.length;
  const eligibleLeads = leads.filter((l) => l.consent_status === "GRANTED" && l.suppressed === 0).length;
  const blockedLeads = totalLeads - eligibleLeads;
  const hotLeads = leads.filter((l) => l.interest_status === "HOT").length;
  const warmAndCallback = leads.filter(
    (l) =>
      l.interest_status === "WARM" ||
      l.interest_status === "CALLBACK" ||
      l.lead_status === "CALLBACK"
  ).length;
  const suppressedLeads = leads.filter((l) => l.suppressed === 1 || l.do_not_call === 1).length;

  const modeBadge = health?.live_dial_allowed ? "Live Mode" : "Simulation Mode";

  const metrics = [
    { label: "Total Leads", value: totalLeads, note: "CRM records" },
    { label: "Eligible for Calling", value: eligibleLeads, note: "Verified consent" },
    { label: "Blocked / Ineligible", value: blockedLeads, note: "Consent or DND" },
    { label: "High Intent (Hot)", value: hotLeads, note: "Site visit / ready" },
    { label: "Warm & Callbacks", value: warmAndCallback, note: "Active follow-ups" },
    { label: "Suppressed / DND", value: suppressedLeads, note: "Opted-out" },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sales & Voice Operations"
        subtitle="Real-time CRM pipeline, consent eligibility, call outcomes, and property inventory."
        badge={<StatusBadge value={health ? modeBadge : "Disconnected"} />}
        actions={
          <>
            <Link
              to="/venture"
              className="inline-flex h-9 items-center gap-1.5 rounded-[8px] border border-[#E7E5E0] bg-white px-3 text-[12px] font-medium text-[#141619] hover:bg-[#F3F2EE]"
            >
              <Compass className="h-3.5 w-3.5 text-[#0F5C4D]" />
              Development Showcase
            </Link>
            <Link
              to="/call-studio"
              className="inline-flex h-9 items-center gap-1.5 rounded-[8px] bg-[#0F5C4D] px-3.5 text-[12px] font-medium text-white hover:bg-[#0B473B]"
            >
              <PhoneCall className="h-3.5 w-3.5" />
              Open Call Studio
            </Link>
          </>
        }
      />

      {leadsErr && (
        <ErrorState
          title="Cannot reach FastAPI backend"
          message={(leadsErr as Error).message}
          onRetry={() => refetchLeads()}
        />
      )}

      {leadsLoading ? (
        <LoadingState label="Loading CRM metrics and pipeline..." />
      ) : (
        <>
          {/* Unified Executive Metric Strip */}
          <Panel>
            <div className="grid grid-cols-2 divide-y divide-[#E7E5E0] sm:grid-cols-3 lg:grid-cols-6 lg:divide-x lg:divide-y-0">
              {metrics.map((m) => (
                <div key={m.label} className="px-4 py-4">
                  <div className="text-[11px] font-medium text-[#5B616E]">{m.label}</div>
                  <div className="mt-1.5 text-[24px] font-semibold tracking-tight text-[#141619] tabular-nums">
                    {m.value}
                  </div>
                  <div className="mt-0.5 text-[11px] text-[#8A909B]">{m.note}</div>
                </div>
              ))}
            </div>
          </Panel>

          {/* Pipeline Distribution + System Readiness */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="min-w-0 lg:col-span-2">
              <LeadPipelineChart leads={leads} />
            </div>
            <div className="min-w-0">
              <SystemHealth status={sysStatus} isError={sysErr} />
            </div>
          </div>

          {/* Registered Property Portfolio Summary */}
          <Panel>
            <PanelHeader
              title={`Active Property Portfolio (${projects.length})`}
              subtitle="Live projects and starting pricing from SQLite"
              action={
                <Link
                  to="/properties"
                  className="inline-flex items-center gap-1 text-[12px] font-medium text-[#0F5C4D] hover:underline"
                >
                  Browse all <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              }
            />
            {projects.length === 0 ? (
              <div className="px-5 py-6 text-[13px] text-[#5B616E]">
                No projects loaded in the property database.
              </div>
            ) : (
              <div className="grid grid-cols-1 divide-y divide-[#E7E5E0] sm:grid-cols-2 sm:divide-y-0 sm:gap-px sm:bg-[#E7E5E0] lg:grid-cols-3">
                {projects.slice(0, 6).map((p) => (
                  <Link
                    key={p.project_id}
                    to="/properties"
                    className="flex items-center justify-between gap-3 bg-white px-5 py-3.5 transition-colors hover:bg-[#FAF9F6]"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-[13px] font-semibold text-[#141619]">
                        {p.project_name}
                      </div>
                      <div className="truncate text-[11px] text-[#5B616E]">
                        {p.location} · {p.configurations}
                      </div>
                    </div>
                    <div className="shrink-0 text-right">
                      <div className="text-[13px] font-semibold text-[#0F5C4D] tabular-nums">
                        ₹{p.base_price_lakh}L
                      </div>
                      <div className="text-[10px] text-[#8A909B] tabular-nums">{p.possession}</div>
                    </div>
                  </Link>
                ))}
              </div>
            )}
          </Panel>

          {/* Recent Call Outcomes + Audit Activity */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="min-w-0 lg:col-span-2">
              {outcomesLoading ? (
                <LoadingState label="Loading recent call outcomes..." />
              ) : (
                <RecentCalls outcomes={outcomes} />
              )}
            </div>
            <div className="min-w-0">
              <ActivityFeed audit={audit} />
            </div>
          </div>
        </>
      )}
    </div>
  );
}
