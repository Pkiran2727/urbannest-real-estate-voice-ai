import { useEffect, useRef } from "react";
import type { ConversationTurn } from "@/types/call";
import { TranscriptMessage } from "./TranscriptMessage";
import { EmptyState } from "@/components/common/EmptyState";

interface ConversationTranscriptProps {
  turns: ConversationTurn[];
  customerName: string;
  fallbackAudioPath?: string | null;
}

export function ConversationTranscript({
  turns,
  customerName,
  fallbackAudioPath,
}: ConversationTranscriptProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const wasNearBottomRef = useRef(true);
  const prevLenRef = useRef(0);

  function handleScroll() {
    const el = containerRef.current;
    if (!el) return;
    wasNearBottomRef.current = el.scrollHeight - el.scrollTop - el.clientHeight < 90;
  }

  useEffect(() => {
    const el = containerRef.current;
    if (el && prevLenRef.current > 0 && turns.length > prevLenRef.current && wasNearBottomRef.current) {
      el.scrollTop = el.scrollHeight;
    }
    prevLenRef.current = turns.length;
  }, [turns.length]);

  if (turns.length === 0) {
    return (
      <div className="flex flex-1 items-center justify-center p-6">
        <EmptyState
          title="No conversation messages yet"
          description="Start a browser simulation or select a live phone call to inspect the real-time transcript."
        />
      </div>
    );
  }

  return (
    <div
      ref={containerRef}
      onScroll={handleScroll}
      className="flex-1 space-y-3 overflow-y-auto bg-[#F7F8FA] p-5"
    >
      {turns.map((turn, idx) => {
        const isLastAssistant =
          turn.role.toLowerCase() === "assistant" && idx === turns.length - 1;
        return (
          <TranscriptMessage
            key={`${idx}-${turn.role}`}
            role={turn.role}
            text={turn.text}
            audioPath={turn.audio || (isLastAssistant ? fallbackAudioPath : null)}
            customerLabel={customerName}
          />
        );
      })}
    </div>
  );
}
