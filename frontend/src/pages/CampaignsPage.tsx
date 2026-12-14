import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { CampaignBuilder } from "@/components/campaigns/CampaignBuilder";
import { CampaignProgress } from "@/components/campaigns/CampaignProgress";
import { CampaignResults } from "@/components/campaigns/CampaignResults";
import { StatusBadge } from "@/components/common/StatusBadge";
import { EmptyState } from "@/components/common/EmptyState";
import { Panel } from "@/components/ui/primitives";
import { useLeads } from "@/hooks/useLeads";
import { useSystemHealth } from "@/hooks/useSystemHealth";
import { campaignService } from "@/services/campaignService";
import { ApiError } from "@/services/apiClient";
import type { CampaignRunResponse } from "@/types/api";

export function CampaignsPage() {
  const { data: leads = [] } = useLeads();
  const { data: health } = useSystemHealth();
  const [pendingRun, setPendingRun] = useState<{ campaignName: string; count: number } | null>(null);
  const [activeName, setActiveName] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [result, setResult] = useState<CampaignRunResponse | null>(null);

  async function executeCampaign() {
    if (!pendingRun) return;
    const { campaignName, count } = pendingRun;
    setPendingRun(null);
    setActiveName(campaignName);
    setIsRunning(true);
    try {
      const res = await campaignService.run(count);
      setResult(res);
      toast.success(`Simulation batch completed across ${res.leads_called} eligible synthetic leads.`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : "Campaign simulation failed");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Campaigns"
        subtitle="Controlled batch qualification simulations on consent-granted synthetic leads. Live PSTN batch dialing is disabled."
        badge={<StatusBadge value={health?.live_dial_allowed ? "Live Mode" : "Simulation Mode"} />}
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div>
          <CampaignBuilder
            leads={leads}
            isRunning={isRunning}
            onRequestRun={(values) => setPendingRun(values)}
          />
        </div>
        <div className="space-y-6 lg:col-span-2">
          {!isRunning && !result ? (
            <Panel className="p-6">
              <EmptyState
                title="No campaign batch executed in this session"
                description="Live PSTN bulk dialing is disabled (LIVE_DIAL_ALLOWED=false). You can run a controlled simulation batch on the left against consent-granted synthetic records to test qualification and DND gating."
              />
            </Panel>
          ) : (
            <>
              <CampaignProgress
                campaignName={activeName || "Simulation Batch"}
                isRunning={isRunning}
                result={result}
              />
              <CampaignResults results={result?.results || []} />
            </>
          )}
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(pendingRun)}
        title="Confirm Campaign Simulation"
        description={
          pendingRun
            ? `Run "${pendingRun.campaignName}" on up to ${pendingRun.count} consent-granted synthetic leads? DND, non-synthetic, and unverified contacts remain strictly blocked.`
            : ""
        }
        confirmLabel="Start Simulation"
        onConfirm={executeCampaign}
        onCancel={() => setPendingRun(null)}
      />
    </div>
  );
}
