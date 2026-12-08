import { RefreshCw } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { EngineStatus } from "@/components/settings/EngineStatus";
import { ConfigurationPanel } from "@/components/settings/ConfigurationPanel";
import { useSystemStatus } from "@/hooks/useSystemHealth";

export function SettingsPage() {
  const { data, isLoading, error, refetch, isFetching } = useSystemStatus();

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings & System Configuration"
        subtitle="Inspect verified operational health across LLM, speech engines, telephony, SQLite, and Qdrant."
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="inline-flex items-center gap-2 rounded-lg border border-[#E5EAF0] bg-white px-3.5 py-2 text-[13px] font-medium text-[#182230] hover:bg-[#F7F8FA]"
          >
            <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
            Re-check Health
          </button>
        }
      />

      {error && <ErrorState message={(error as Error).message} onRetry={() => refetch()} />}
      {isLoading ? (
        <LoadingState label="Running live engine health checks..." />
      ) : data ? (
        <EngineStatus status={data} />
      ) : null}

      <ConfigurationPanel status={data} />
    </div>
  );
}
