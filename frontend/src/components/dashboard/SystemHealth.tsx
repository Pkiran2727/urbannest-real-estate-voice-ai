import type { SystemStatusResponse } from "@/types/api";
import { StatusBadge } from "@/components/common/StatusBadge";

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
      label: "SQLite Database",
      detail: status?.database.counts
        ? `${status.database.counts.leads ?? 0} leads · ${status.database.counts.call_outcomes ?? 0} calls`
        : "Primary CRM Store",
      badge: status?.database.status || "Disconnected",
    },
    {
      label: "Ollama Connection",
      detail: status?.ollama.base_url || "Local Inference",
      badge: status?.ollama.status || "Disconnected",
    },
    {
      label: "Configured LLM",
      detail: status?.ollama.configured_model
        ? `Ollama (${status.ollama.configured_model})${status.cloud_llm.groq_configured ? " + Groq" : ""}`
        : "Local Ollama",
      badge: status?.ollama.model_available
        ? "Connected"
        : status?.cloud_llm.groq_configured
        ? "Configured"
        : "Unavailable",
    },
    {
      label: "STT Engine",
      detail: status?.stt.engine || "Speech Recognition",
      badge: status?.stt.status || "Unavailable",
    },
    {
      label: "Simulator TTS",
      detail: status?.simulator_tts?.provider || "gTTS (Google Text-to-Speech)",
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
        ? `${status.telephony.provider} · ${status.telephony.credentials_configured ? "Credentials Configured" : "Credentials Missing"}`
        : "Twilio PSTN",
      badge: status?.telephony.status || "Simulation Mode",
    },
    {
      label: "Property Knowledge Base",
      detail: status?.knowledge_base.points_count
        ? `${status.knowledge_base.points_count} brochure vectors`
        : "Qdrant Local Store",
      badge: status?.knowledge_base.status || "Unavailable",
    },
  ];

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="mb-4">
        <h2 className="text-[17px] font-semibold text-[#182230]">AI Engine & Infrastructure</h2>
        <p className="text-[12px] text-[#64748B]">Live verified component health checks</p>
      </div>
      <div className="space-y-2.5">
        {items.map((item) => (
          <div
            key={item.label}
            className="flex items-center justify-between gap-3 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA]/60 px-3 py-2"
          >
            <div className="min-w-0">
              <div className="text-[13px] font-medium text-[#182230]">{item.label}</div>
              <div className="truncate text-[11px] text-[#64748B]">{item.detail}</div>
            </div>
            <StatusBadge value={item.badge} className="shrink-0" />
          </div>
        ))}
      </div>
    </div>
  );
}
