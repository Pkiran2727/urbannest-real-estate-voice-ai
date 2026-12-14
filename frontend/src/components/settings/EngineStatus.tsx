import type { SystemStatusResponse } from "@/types/api";
import { StatusBadge } from "@/components/common/StatusBadge";

export function EngineStatus({ status }: { status: SystemStatusResponse }) {
  const cards = [
    {
      title: "LLM (Local & Cloud)",
      badge: status.ollama.status,
      rows: [
        ["Ollama Connection", status.ollama.status],
        ["Configured Model", status.ollama.configured_model],
        ["Model Available", status.ollama.model_available ? "Yes" : "No"],
        ["Base URL", status.ollama.base_url],
        ["Cloud Fallback", status.cloud_llm.status],
      ],
    },
    {
      title: "Speech-to-Text (STT)",
      badge: status.stt.status,
      rows: [
        ["Configured Engine", status.stt.engine],
        ["Availability", status.stt.status],
        ["Supported Languages", status.stt.languages.join(", ")],
      ],
    },
    {
      title: "Text-to-Speech (TTS)",
      badge: status.simulator_tts?.status || status.tts.status,
      rows: [
        ["Simulator TTS", status.simulator_tts?.provider || "gTTS (Google Text-to-Speech)"],
        ["Simulator Status", status.simulator_tts?.status || "Unavailable"],
        ["Telephony TTS", status.telephony_tts?.provider || "Sarvam Bulbul v3"],
        ["Telephony TTS Status", status.telephony_tts?.status || "Not Configured"],
        ["Telephony Voice", status.telephony_tts?.voice || status.tts.voice],
      ],
    },
    {
      title: "Telephony",
      badge: status.telephony.status,
      rows: [
        ["Provider", status.telephony.provider],
        ["Live Dialing Permission", status.telephony.live_dial_allowed ? "Allowed" : "Blocked (Simulation)"],
        ["Twilio Credentials", status.telephony.credentials_configured ? "Configured" : "Missing"],
        ["Caller ID Configured", status.telephony.caller_id_configured ? "Configured" : "Not Configured"],
      ],
    },
    {
      title: "Database (SQLite)",
      badge: status.database.status,
      rows: [
        ["Connection", status.database.status],
        ["Leads Count", String(status.database.counts.leads ?? 0)],
        ["Call Outcomes", String(status.database.counts.call_outcomes ?? 0)],
        ["Projects", String(status.database.counts.projects ?? 0)],
      ],
    },
    {
      title: "Knowledge Base (Qdrant)",
      badge: status.knowledge_base.status,
      rows: [
        ["Qdrant Availability", status.knowledge_base.status],
        ["Collection", status.knowledge_base.collection],
        ["Indexed Chunks", String(status.knowledge_base.points_count ?? 0)],
      ],
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-3">
      {cards.map((card) => (
        <div
          key={card.title}
          className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]"
        >
          <div className="mb-4 flex items-center justify-between border-b border-[#E5EAF0] pb-3">
            <h2 className="text-[16px] font-semibold text-[#182230]">{card.title}</h2>
            <StatusBadge value={card.badge} />
          </div>
          <dl className="space-y-2.5 text-[13px]">
            {card.rows.map(([k, v]) => (
              <div key={k} className="flex items-center justify-between gap-2">
                <dt className="text-[#64748B]">{k}</dt>
                <dd className="text-right font-medium text-[#182230]">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      ))}
    </div>
  );
}
