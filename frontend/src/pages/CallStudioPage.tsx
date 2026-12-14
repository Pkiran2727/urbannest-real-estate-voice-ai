import { PageHeader } from "@/components/layout/PageHeader";
import { CallConsole } from "@/components/calls/CallConsole";
import { StatusBadge } from "@/components/common/StatusBadge";
import { Panel } from "@/components/ui/primitives";
import { useSystemHealth, useSystemStatus } from "@/hooks/useSystemHealth";

export function CallStudioPage() {
  const { data: health } = useSystemHealth();
  const { data: sysStatus } = useSystemStatus();

  const liveAllowed = Boolean(health?.live_dial_allowed);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Call Studio"
        subtitle="Simulate multilingual voice conversations and inspect real-time CRM qualification with strict PSTN safety gates."
        badge={<StatusBadge value={liveAllowed ? "Live Mode" : "Simulation Mode"} />}
      />

      {/* Explicit Engine & Eligibility Separation Strip */}
      <Panel>
        <div className="grid grid-cols-1 divide-y divide-[#E7E5E0] sm:grid-cols-2 lg:grid-cols-5 lg:divide-x lg:divide-y-0">
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">1. Browser Simulation</div>
            <div className="mt-1 flex items-center justify-between gap-2">
              <span className="text-[12px] font-medium text-[#141619]">Local Text/Audio</span>
              <StatusBadge value="Available" />
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">2. TTS Engines</div>
            <div className="mt-1 flex items-center justify-between gap-2">
              <span className="truncate text-[12px] font-medium text-[#141619]">
                {sysStatus?.simulator_tts?.provider ? "gTTS / Sarvam v3" : "gTTS"}
              </span>
              <StatusBadge value={sysStatus?.simulator_tts?.status || "Unavailable"} />
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">3. LLM / Ollama</div>
            <div className="mt-1 flex items-center justify-between gap-2">
              <span className="truncate text-[12px] font-medium text-[#141619]">
                {sysStatus?.ollama.configured_model || "Ollama"}
              </span>
              <StatusBadge value={sysStatus?.ollama.status || "Disconnected"} />
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">4. Telephony Config</div>
            <div className="mt-1 flex items-center justify-between gap-2">
              <span className="text-[12px] font-medium text-[#141619]">
                {sysStatus?.telephony.credentials_configured ? "Twilio Configured" : "Creds Missing"}
              </span>
              <StatusBadge
                value={sysStatus?.telephony.credentials_configured ? "Configured" : "Not Configured"}
              />
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">5. Real PSTN Dialing</div>
            <div className="mt-1 flex flex-wrap items-center justify-between gap-1.5">
              <span className="text-[12px] font-medium text-[#141619]">
                {liveAllowed ? "Enabled" : "Disabled"}
              </span>
              <StatusBadge value={liveAllowed ? "Live Dial Enabled" : "Blocked — Live Dial Disabled"} />
            </div>
          </div>
        </div>
      </Panel>

      <CallConsole />
    </div>
  );
}
