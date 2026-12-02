import {
  Flame,
  PhoneForwarded,
  PhoneOff,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { MetricCard } from "@/components/dashboard/MetricCard";
import { LeadPipelineChart } from "@/components/dashboard/LeadPipelineChart";
import { RecentCalls } from "@/components/dashboard/RecentCalls";
import { SystemHealth } from "@/components/dashboard/SystemHealth";
import { ActivityFeed } from "@/components/dashboard/ActivityFeed";
import { useLeads } from "@/hooks/useLeads";
import { useOutcomes } from "@/hooks/useLiveCalls";
import { useAuditLogs } from "@/hooks/useScenarios";
import { useSystemHealth, useSystemStatus } from "@/hooks/useSystemHealth";
import { getGreetingByIST } from "@/lib/formatters";

export function OverviewPage() {
  const { data: leads = [], isLoading: leadsLoading, error: leadsErr, refetch: refetchLeads } = useLeads();
  const { data: outcomes = [], isLoading: outcomesLoading } = useOutcomes(20);
  const { data: audit } = useAuditLogs(15);
  const { data: health } = useSystemHealth();
  const { data: sysStatus, isError: sysErr } = useSystemStatus();

  const totalLeads = leads.length;
  const eligibleLeads = leads.filter((l) => l.consent_status === "GRANTED" && l.suppressed === 0).length;
  const hotLeads = leads.filter((l) => l.interest_status === "HOT").length;
  const warmLeads = leads.filter((l) => l.interest_status === "WARM").length;
  const callbackLeads = leads.filter(
    (l) => l.interest_status === "CALLBACK" || l.lead_status === "CALLBACK"
  ).length;
  const suppressedLeads = leads.filter((l) => l.suppressed === 1 || l.do_not_call === 1).length;

  const modeBadge = health?.live_dial_allowed ? "Live Mode" : "Simulation Mode";

  return (
    <div>
      <PageHeader
        title={`${getGreetingByIST()} UrbanNest AI Operations Overview`}
        subtitle="Monitor your leads, customer conversations, qualification activity and property enquiries from one place."
        badge={<StatusBadge value={health ? modeBadge : "Disconnected"} />}
      />

      {leadsErr && (
        <div className="mb-6">
          <ErrorState
            title="Cannot reach FastAPI backend"
            message={(leadsErr as Error).message}
            onRetry={() => refetchLeads()}
          />
        </div>
      )}

      {leadsLoading ? (
        <LoadingState label="Loading CRM metrics and pipeline..." />
      ) : (
        <>
          {/* Section B: 6 KPI Cards */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-6">
            <MetricCard
              title="Total Leads"
              value={totalLeads}
              description="Ingested CRM contacts"
              icon={Users}
              accent="navy"
            />
            <MetricCard
              title="Consent-Eligible"
              value={eligibleLeads}
              description="Verified consent & active"
              icon={ShieldCheck}
              accent="teal"
            />
            <MetricCard
              title="Hot Leads"
              value={hotLeads}
              description="High purchase intent"
              icon={Flame}
              accent="success"
            />
            <MetricCard
              title="Warm Leads"
              value={warmLeads}
              description="Engaged prospects"
              icon={Sparkles}
              accent="warning"
            />
            <MetricCard
              title="Callback Requests"
              value={callbackLeads}
              description="Scheduled follow-ups"
              icon={PhoneForwarded}
              accent="info"
            />
            <MetricCard
              title="Suppressed / DND"
              value={suppressedLeads}
              description="Opted-out contacts"
              icon={PhoneOff}
              accent="danger"
            />
          </div>

          {/* Section C & E: Pipeline Chart + AI Engine Status */}
          <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
            <div className="min-w-0 lg:col-span-2">
              <LeadPipelineChart leads={leads} />
            </div>
            <div className="min-w-0">
              <SystemHealth status={sysStatus} isError={sysErr} />
            </div>
          </div>

          {/* Section D & F: Recent Call Activity + Activity Feed */}
          <div className="mt-6 grid grid-cols-1 gap-6 xl:grid-cols-3">
            <div className="min-w-0 xl:col-span-2">
              {outcomesLoading ? (
                <LoadingState label="Loading call activity..." />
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
