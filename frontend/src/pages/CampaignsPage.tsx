import { useState } from "react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { ConfirmDialog } from "@/components/common/ConfirmDialog";
import { CampaignBuilder } from "@/components/campaigns/CampaignBuilder";
import { CampaignProgress } from "@/components/campaigns/CampaignProgress";
import { CampaignResults } from "@/components/campaigns/CampaignResults";
import { useLeads } from "@/hooks/useLeads";
import { campaignService } from "@/services/campaignService";
import { ApiError } from "@/services/apiClient";
import type { CampaignRunResponse } from "@/types/api";

export function CampaignsPage() {
  const { data: leads = [] } = useLeads();
  const [pendingRun, setPendingRun] = useState<{ campaignName: string; count: number } | null>(null);
  const [activeName, setActiveName] = useState("Hyderabad Qualification Run");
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
      toast.success(`Campaign completed across ${res.leads_called} eligible leads.`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : "Campaign run failed");
    } finally {
      setIsRunning(false);
    }
  }

  return (
    <div>
      <PageHeader
        title="AI Outbound Campaign Management"
        subtitle="Run controlled lead qualification simulations with consent and suppression safeguards."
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
          <CampaignProgress campaignName={activeName} isRunning={isRunning} result={result} />
          <CampaignResults results={result?.results || []} />
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(pendingRun)}
        title="Confirm Campaign Simulation"
        description={
          pendingRun
            ? `Run "${pendingRun.campaignName}" on up to ${pendingRun.count} consent-granted synthetic leads? DND and unverified contacts remain strictly blocked.`
            : ""
        }
        confirmLabel="Start Simulation"
        onConfirm={executeCampaign}
        onCancel={() => setPendingRun(null)}
      />
    </div>
  );
}
