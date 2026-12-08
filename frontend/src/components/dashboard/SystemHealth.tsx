import type { SystemStatusResponse } from "@/types/api";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Panel, PanelHeader } from "@/components/ui/primitives";

interface SystemHealthProps {
  status?: SystemStatusResponse;
  isError: boolean;
}

export function SystemHealth({ status, isError }: SystemHealthProps) {
  const items = [
    {
      label: "FastAPI Backend",
      detail: status?.backend.mode || "API Gateway",
      badge: isError ? "Disconnected" : status?.backend.status || "Disconnected",
    },
    {
      label: "SQLite CRM Store",
      detail: status?.database.counts
        ? `${status.database.counts.leads ?? 0} leads · ${status.database.counts.call_outcomes ?? 0} calls`
        : "Primary Store",
      badge: status?.database.status || "Disconnected",
    },
    {
      label: "Ollama LLM",
      detail: status?.ollama.configured_model || "Local Inference",
      badge: status?.ollama.model_available
        ? "Connected"
        : status?.cloud_llm.groq_configured
        ? "Configured"
        : "Unavailable",
    },
    {
      label: "Simulator TTS",
      detail: status?.simulator_tts?.provider || "gTTS",
      badge: status?.simulator_tts?.status || status?.tts.status || "Unavailable",
    },
    {
      label: "Telephony TTS",
      detail: status?.telephony_tts?.provider || "Sarvam Bulbul v3",
      badge: status?.telephony_tts?.status || "Not Configured",
    },
    {
      label: "Telephony Provider",
      detail: status?.telephony
        ? `${status.telephony.provider} · ${status.telephony.credentials_configured ? "Creds Configured" : "Creds Missing"}`
        : "Twilio PSTN",
      badge: status?.telephony.status || "Simulation Mode",
    },
    {
      label: "Knowledge Base",
      detail: status?.knowledge_base.points_count
        ? `${status.knowledge_base.points_count} brochure vectors`
        : "Qdrant Vector Store",
      badge: status?.knowledge_base.status || "Unavailable",
    },
  ];

  return (
    <Panel className="h-full">
      <PanelHeader
        title="System Readiness"
        subtitle="Verified local & telephony engine status"
      />
      <div className="divide-y divide-[#E7E5E0]">
        {items.map((item) => (
          <div
            key={item.label}
            className="flex items-center justify-between gap-3 px-5 py-2.5"
          >
            <div className="min-w-0">
              <div className="text-[12px] font-medium text-[#141619]">{item.label}</div>
              <div className="truncate text-[11px] text-[#5B616E]">{item.detail}</div>
            </div>
            <StatusBadge value={item.badge} className="shrink-0" />
          </div>
        ))}
      </div>
    </Panel>
  );
}
