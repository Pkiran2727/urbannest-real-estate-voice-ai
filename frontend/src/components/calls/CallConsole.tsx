import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Send, ShieldAlert, ShieldCheck } from "lucide-react";
import { toast } from "sonner";
import { useLeads } from "@/hooks/useLeads";
import { useLiveCalls } from "@/hooks/useLiveCalls";
import { useSystemHealth } from "@/hooks/useSystemHealth";
import { callsService } from "@/services/callsService";
import { ApiError } from "@/services/apiClient";
import type { ConversationTurn, SimulationStateResponse } from "@/types/call";
import { CallStatus } from "./CallStatus";
import { ConversationTranscript } from "./ConversationTranscript";
import { QualificationPanel, type QualificationSnapshot } from "./QualificationPanel";
import { CallControls } from "./CallControls";
import { StatusBadge } from "@/components/common/StatusBadge";
import { formatBudgetRange, formatIST, maskPhoneNumber } from "@/lib/formatters";

const QUICK_RESPONSES = [
  "I need a 3 BHK in Kokapet.",
  "My budget is around ₹1 Crore.",
  "Please explain the amenities.",
  "I want to schedule a site visit.",
  "Please call me later.",
  "Do not call me again.",
];

function parseLiveTranscript(raw?: string | null): ConversationTurn[] {
  return (raw || "")
    .split("\n")
    .filter((ln) => ln.trim().length > 0)
    .map((line) => {
      if (line.startsWith("ASSISTANT:")) {
        return { role: "assistant", text: line.slice("ASSISTANT:".length).trim() };
      }
      if (line.startsWith("CUSTOMER:")) {
        return { role: "customer", text: line.slice("CUSTOMER:".length).trim() };
      }
      return { role: "assistant", text: line.trim() };
    });
}

export function CallConsole() {
  const [searchParams] = useSearchParams();
  const initialLeadParam = searchParams.get("leadId");

  const { data: leads = [] } = useLeads();
  const { data: health } = useSystemHealth();

  const [selectedLeadId, setSelectedLeadId] = useState<string>(initialLeadParam || "");
  const [leadSearch, setLeadSearch] = useState("");
  const [mode, setMode] = useState<"live" | "sim">("live");
  const [activeLiveSid, setActiveLiveSid] = useState<string | null>(null);
  const [isPollingLive, setIsPollingLive] = useState(false);

  // Browser simulation state
  const [simActive, setSimActive] = useState(false);
  const [simLanguage, setSimLanguage] = useState("Telugu");
  const [simTurns, setSimTurns] = useState<ConversationTurn[]>([]);
  const [simState, setSimState] = useState<SimulationStateResponse | null>(null);
  const [utteranceInput, setUtteranceInput] = useState("");
  const [isStartingSim, setIsStartingSim] = useState(false);
  const [isSendingTurn, setIsSendingTurn] = useState(false);
  const [isDialingLive, setIsDialingLive] = useState(false);

  const { data: liveCalls = [], refetch: refetchLiveCalls } = useLiveCalls(
    mode === "live" && isPollingLive,
    20
  );

  // Stop live polling on unmount
  useEffect(() => {
    return () => setIsPollingLive(false);
  }, []);

  // Default lead selection
  useEffect(() => {
    if (!selectedLeadId && leads.length > 0) {
      const firstEligible = leads.find((l) => l.consent_status === "GRANTED" && l.suppressed === 0);
      setSelectedLeadId(firstEligible?.lead_id || leads[0].lead_id);
    }
  }, [leads, selectedLeadId]);

  const filteredLeads = useMemo(() => {
    const q = leadSearch.trim().toLowerCase();
    if (!q) return leads;
    return leads.filter(
      (l) => l.name.toLowerCase().includes(q) || l.lead_id.toLowerCase().includes(q)
    );
  }, [leads, leadSearch]);

  const selectedLead = useMemo(
    () => leads.find((l) => l.lead_id === selectedLeadId) || null,
    [leads, selectedLeadId]
  );

  const isEligible = Boolean(
    selectedLead &&
      selectedLead.consent_status === "GRANTED" &&
      selectedLead.suppressed === 0 &&
      selectedLead.do_not_call === 0
  );

  const eligibilityReason = !selectedLead
    ? "No lead selected"
    : selectedLead.suppressed === 1 || selectedLead.do_not_call === 1
    ? "Suppressed / Do-Not-Call active"
    : selectedLead.consent_status !== "GRANTED"
    ? `Consent is ${selectedLead.consent_status}`
    : "Eligible for call";

  // Select active live call record
  const currentLiveCall = useMemo(() => {
    if (liveCalls.length === 0) return null;
    if (activeLiveSid) {
      const match = liveCalls.find((c) => (c.notes || "").includes(activeLiveSid));
      if (match) return match;
    }
    return liveCalls[0];
  }, [liveCalls, activeLiveSid]);

  // Stop polling once live call enters terminal status
  useEffect(() => {
    if (
      isPollingLive &&
      currentLiveCall &&
      ["DO_NOT_CALL", "HUMAN_HANDOFF", "FAILED", "NO_ANSWER"].includes(currentLiveCall.status)
    ) {
      setIsPollingLive(false);
    }
  }, [isPollingLive, currentLiveCall]);

  async function handleStartSim() {
    if (!selectedLead || !isEligible) return;
    setIsStartingSim(true);
    try {
      const res = await callsService.startSimulation(selectedLead.lead_id);
      setMode("sim");
      setIsPollingLive(false);
      setSimActive(true);
      setSimLanguage(res.language || "Telugu");
      setSimTurns(res.turns || [{ role: "assistant", text: res.assistant_greeting }]);
      setSimState(null);
      toast.success(`Simulation connected for ${selectedLead.name}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : "Failed to start simulation");
    } finally {
      setIsStartingSim(false);
    }
  }

  function handleResetSim() {
    setSimActive(false);
    setSimTurns([]);
    setSimState(null);
  }

  async function handleSendUtterance(text: string) {
    const trimmed = text.trim();
    if (!trimmed || !selectedLead || !simActive) return;
    setIsSendingTurn(true);
    try {
      const res = await callsService.sendTurn({
        lead_id: selectedLead.lead_id,
        user_text: trimmed,
        language: simLanguage,
        turns: simTurns,
      });
      setSimTurns(res.turns);
      setSimState(res);
      setSimLanguage(res.language || simLanguage);
      setUtteranceInput("");
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : "Turn processing failed");
    } finally {
      setIsSendingTurn(false);
    }
  }

  async function handleDialLive(values: { to_number: string; host_url: string }) {
    if (!selectedLead || !isEligible) return;
    setIsDialingLive(true);
    try {
      const res = await callsService.dialLive({
        to_number: values.to_number,
        lead_id: selectedLead.lead_id,
        host_url: values.host_url,
      });
      setMode("live");
      setActiveLiveSid(res.call_sid);
      setIsPollingLive(true);
      toast.success(`Call initiated (${res.call_sid}). Polling live transcript every 3s.`);
      await refetchLiveCalls();
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : "Live dial failed");
    } finally {
      setIsDialingLive(false);
    }
  }

  const displayedTurns: ConversationTurn[] =
    mode === "sim"
      ? simTurns.map((t, idx) =>
          idx === simTurns.length - 1 && t.role === "assistant" && simState?.assistant_audio_path
            ? { ...t, audio: simState.assistant_audio_path }
            : t
        )
      : parseLiveTranscript(currentLiveCall?.transcript);

  const qualification: QualificationSnapshot =
    mode === "sim" && simState
      ? {
          language: simState.language,
          interest: simState.interest_classification,
          status: simState.status,
          location: simState.extracted_requirements?.preferred_location,
          bhk: simState.extracted_requirements?.bhk,
          budgetMin: simState.extracted_requirements?.budget_min,
          budgetMax: simState.extracted_requirements?.budget_max,
          timeline: simState.extracted_requirements?.purchase_timeline,
          projectName: simState.extracted_requirements?.project_name || simState.selected_project,
          siteVisitRequested: simState.site_visit_requested,
          humanHandoff: simState.human_review_required,
        }
      : {
          language: currentLiveCall?.language_used || selectedLead?.preferred_language,
          interest: currentLiveCall?.interest || selectedLead?.interest_status,
          status: currentLiveCall?.status || "COMPLETED",
          location: currentLiveCall?.preferred_location || selectedLead?.preferred_location,
          bhk: currentLiveCall?.bhk || selectedLead?.bhk,
          budgetMin: currentLiveCall?.budget_min ?? selectedLead?.budget_min,
          budgetMax: currentLiveCall?.budget_max ?? selectedLead?.budget_max,
          timeline: currentLiveCall?.purchase_timeline || selectedLead?.purchase_timeline,
          projectName: currentLiveCall?.project_name || selectedLead?.project_interest,
          siteVisitRequested: currentLiveCall?.site_visit_requested === 1,
          callbackAt: currentLiveCall?.callback_at || selectedLead?.follow_up_date,
          humanHandoff: currentLiveCall?.human_review_required === 1,
        };

  const sessionStatusLabel =
    mode === "sim"
      ? simActive
        ? simState?.status || "Simulation Mode"
        : "Not Started"
      : isPollingLive
      ? "In Progress"
      : currentLiveCall?.status || "Completed";

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[280px_minmax(0,1fr)] xl:grid-cols-[280px_minmax(0,1fr)_300px]">
      {/* LEFT PANEL: Customer Context & Controls (~280px) */}
      <div className="space-y-4">
        <div className="rounded-xl border border-[#E5EAF0] bg-white p-4 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
          <h2 className="text-[15px] font-semibold text-[#182230]">Customer Context</h2>
          <input
            type="text"
            value={leadSearch}
            onChange={(e) => setLeadSearch(e.target.value)}
            placeholder="Filter leads..."
            className="mt-3 h-8 w-full rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-2.5 text-[12px] text-[#182230] focus:border-[#183B56] focus:bg-white focus:outline-none"
          />
          <select
            aria-label="Select customer lead"
            value={selectedLeadId}
            onChange={(e) => {
              setSelectedLeadId(e.target.value);
              handleResetSim();
            }}
            className="mt-2 h-9 w-full rounded-lg border border-[#E5EAF0] bg-white px-2.5 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
          >
            {filteredLeads.map((l) => (
              <option key={l.lead_id} value={l.lead_id}>
                {l.lead_id} — {l.name}
              </option>
            ))}
          </select>

          {selectedLead && (
            <div className="mt-4 space-y-2 border-t border-[#E5EAF0] pt-3 text-[12px]">
              <div className="flex items-center justify-between">
                <span className="font-semibold text-[#182230]">{selectedLead.name}</span>
                <StatusBadge value={selectedLead.consent_status} />
              </div>
              <div className="text-[#64748B]">
                Phone: <span className="text-[#182230]">{maskPhoneNumber(selectedLead.phone_number)}</span>
              </div>
              <div className="text-[#64748B]">
                Language: <span className="text-[#182230]">{selectedLead.preferred_language || "Telugu"}</span>
              </div>
              <div className="text-[#64748B]">
                Project: <span className="text-[#182230]">{selectedLead.project_interest || "Open"}</span>
              </div>
              <div className="text-[#64748B]">
                Location / BHK:{" "}
                <span className="text-[#182230]">
                  {selectedLead.preferred_location || "Open"} · {selectedLead.bhk || "Open"}
                </span>
              </div>
              <div className="text-[#64748B]">
                Budget:{" "}
                <span className="text-[#182230]">
                  {formatBudgetRange(selectedLead.budget_min, selectedLead.budget_max, selectedLead.budget_range)}
                </span>
              </div>
              <div className="text-[#64748B]">
                Last Call: <span className="text-[#182230]">{formatIST(selectedLead.last_call_at)}</span>
              </div>

              <div
                className={`mt-2 flex items-center gap-2 rounded-lg border px-2.5 py-2 text-[12px] font-medium ${
                  isEligible
                    ? "border-[#A7F3D0] bg-[#ECFDF5] text-[#16845B]"
                    : "border-[#FECACA] bg-[#FEF2F2] text-[#C94A4A]"
                }`}
              >
                {isEligible ? <ShieldCheck className="h-4 w-4 shrink-0" /> : <ShieldAlert className="h-4 w-4 shrink-0" />}
                <span>{eligibilityReason}</span>
              </div>
            </div>
          )}
        </div>

        <CallControls
          eligible={isEligible}
          liveDialAllowed={Boolean(health?.live_dial_allowed)}
          simActive={simActive}
          isStartingSim={isStartingSim}
          isDialingLive={isDialingLive}
          onStartSim={handleStartSim}
          onResetSim={handleResetSim}
          onDialLive={handleDialLive}
        />
      </div>

      {/* CENTRE PANEL: Conversation Workspace */}
      <div className="flex min-h-[580px] max-h-[760px] flex-col overflow-hidden rounded-xl border border-[#E5EAF0] bg-white shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
        {/* Mode switcher + Live call selector */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5EAF0] bg-[#F7F8FA] px-4 py-2.5">
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={() => setMode("live")}
              className={`rounded-lg px-3 py-1 text-[12px] font-medium ${
                mode === "live"
                  ? "bg-[#183B56] text-white"
                  : "bg-white text-[#64748B] hover:text-[#182230]"
              }`}
            >
              Live PSTN Transcripts ({liveCalls.length})
            </button>
            <button
              type="button"
              onClick={() => {
                setMode("sim");
                setIsPollingLive(false);
              }}
              className={`rounded-lg px-3 py-1 text-[12px] font-medium ${
                mode === "sim"
                  ? "bg-[#183B56] text-white"
                  : "bg-white text-[#64748B] hover:text-[#182230]"
              }`}
            >
              Browser Simulator
            </button>
          </div>

          {mode === "live" && liveCalls.length > 0 && (
            <div className="flex items-center gap-2">
              <select
                aria-label="Select live call recording"
                value={currentLiveCall?.attempt_id || ""}
                onChange={(e) => {
                  const chosen = liveCalls.find((c) => c.attempt_id === e.target.value);
                  setActiveLiveSid(chosen?.notes?.replace("TWILIO_LIVE:", "") || null);
                }}
                className="h-8 max-w-[260px] rounded-lg border border-[#E5EAF0] bg-white px-2 text-[12px] text-[#182230]"
              >
                {liveCalls.map((lc) => (
                  <option key={lc.attempt_id} value={lc.attempt_id}>
                    {lc.attempt_id} · {formatIST(lc.created_at)}
                  </option>
                ))}
              </select>
              <label className="flex items-center gap-1.5 text-[12px] text-[#64748B]">
                <input
                  type="checkbox"
                  checked={isPollingLive}
                  onChange={(e) => setIsPollingLive(e.target.checked)}
                />
                Poll 3s
              </label>
            </div>
          )}
        </div>

        <CallStatus
          sessionLabel={sessionStatusLabel}
          customerName={
            mode === "sim" ? selectedLead?.name : currentLiveCall?.lead_name || currentLiveCall?.lead_id
          }
          language={mode === "sim" ? simLanguage : currentLiveCall?.language_used || "Telugu"}
          timestamp={mode === "live" && currentLiveCall ? formatIST(currentLiveCall.created_at) : undefined}
          isLivePolling={mode === "live" && isPollingLive}
          onRefresh={mode === "live" ? () => refetchLiveCalls() : undefined}
        />

        <ConversationTranscript
          turns={displayedTurns}
          customerName={
            mode === "sim"
              ? selectedLead?.name || "Customer"
              : currentLiveCall?.lead_name || currentLiveCall?.lead_id || "Customer"
          }
          fallbackAudioPath={mode === "live" ? currentLiveCall?.audio_path : simState?.assistant_audio_path}
        />

        {/* Browser Simulation Input Bar */}
        {mode === "sim" && (
          <div className="border-t border-[#E5EAF0] bg-white p-4">
            <div className="mb-2.5 flex flex-wrap gap-1.5">
              {QUICK_RESPONSES.map((qr) => (
                <button
                  key={qr}
                  type="button"
                  disabled={!simActive || isSendingTurn}
                  onClick={() => handleSendUtterance(qr)}
                  className="rounded-full border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1 text-[11px] font-medium text-[#182230] hover:border-[#168C83] hover:bg-[#F0FDFA] disabled:opacity-40"
                >
                  {qr}
                </button>
              ))}
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSendUtterance(utteranceInput);
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={utteranceInput}
                onChange={(e) => setUtteranceInput(e.target.value)}
                disabled={!simActive || isSendingTurn}
                placeholder={
                  simActive
                    ? "Type customer message in Telugu, English, or Hindi..."
                    : "Click Start Simulation to begin..."
                }
                className="h-10 flex-1 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:bg-white focus:outline-none disabled:opacity-50"
              />
              <button
                type="submit"
                disabled={!simActive || !utteranceInput.trim() || isSendingTurn}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#183B56] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#14243A] disabled:opacity-45"
              >
                <Send className="h-3.5 w-3.5" />
                {isSendingTurn ? "Sending..." : "Send"}
              </button>
            </form>
          </div>
        )}
      </div>

      {/* RIGHT PANEL: Live Qualification (~300px, stacked below on tablet/mobile) */}
      <div className="lg:col-span-2 xl:col-span-1">
        <QualificationPanel data={qualification} />
      </div>
    </div>
  );
}
