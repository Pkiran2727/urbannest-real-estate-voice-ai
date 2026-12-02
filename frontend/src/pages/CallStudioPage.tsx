import { PageHeader } from "@/components/layout/PageHeader";
import { CallConsole } from "@/components/calls/CallConsole";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useSystemHealth } from "@/hooks/useSystemHealth";

export function CallStudioPage() {
  const { data: health } = useSystemHealth();

  return (
    <div>
      <PageHeader
        title="AI Call Studio"
        subtitle="Conduct live PSTN outbound calls or simulate multi-lingual conversations with real-time CRM qualification."
        badge={<StatusBadge value={health?.live_dial_allowed ? "Live Mode" : "Simulation Mode"} />}
      />
      <CallConsole />
    </div>
  );
}
