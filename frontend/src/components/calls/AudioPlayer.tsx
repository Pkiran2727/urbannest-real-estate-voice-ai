import { Volume2 } from "lucide-react";
import { resolveBackendAudioUrl } from "@/services/apiClient";

export function AudioPlayer({ audioPath, label }: { audioPath?: string | null; label?: string }) {
  const url = resolveBackendAudioUrl(audioPath);
  if (!url) return null;

  return (
    <div className="mt-2 flex items-center gap-2 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
      <Volume2 className="h-4 w-4 shrink-0 text-[#168C83]" />
      {label && <span className="text-[11px] font-medium text-[#64748B]">{label}</span>}
      <audio controls preload="none" src={url} className="h-7 w-full max-w-xs" />
    </div>
  );
}
