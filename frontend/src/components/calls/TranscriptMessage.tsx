import { Bot, User } from "lucide-react";
import { cn } from "@/lib/utils";
import { AudioPlayer } from "./AudioPlayer";

interface TranscriptMessageProps {
  role: string;
  text: string;
  audioPath?: string | null;
  customerLabel?: string;
  timestamp?: string;
}

export function TranscriptMessage({
  role,
  text,
  audioPath,
  customerLabel = "Customer",
  timestamp,
}: TranscriptMessageProps) {
  const isAssistant = role.toLowerCase() === "assistant";

  return (
    <div className={cn("flex w-full", isAssistant ? "justify-start" : "justify-end")}>
      <div
        className={cn(
          "max-w-[85%] rounded-2xl border px-4 py-3 text-[14px] leading-relaxed shadow-[0_1px_2px_rgba(16,24,40,0.04)]",
          isAssistant
            ? "rounded-bl-sm border-[#BCE3DF] bg-[#F0FDFA] text-[#182230]"
            : "rounded-br-sm border-[#E5EAF0] bg-white text-[#182230]"
        )}
      >
        <div className="mb-1 flex items-center justify-between gap-4">
          <span
            className={cn(
              "inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide",
              isAssistant ? "text-[#168C83]" : "text-[#183B56]"
            )}
          >
            {isAssistant ? <Bot className="h-3.5 w-3.5" /> : <User className="h-3.5 w-3.5" />}
            {isAssistant ? "Priya · UrbanNest AI" : customerLabel}
          </span>
          {timestamp && <span className="text-[11px] text-[#64748B]">{timestamp}</span>}
        </div>
        <p className="whitespace-pre-wrap break-words text-[14px] text-[#182230]">{text}</p>
        {isAssistant && audioPath && <AudioPlayer audioPath={audioPath} />}
      </div>
    </div>
  );
}
