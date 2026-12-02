import { Lock } from "lucide-react";
import { API_BASE_URL } from "@/services/apiClient";

export function ConfigurationPanel() {
  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="flex items-center gap-2">
        <Lock className="h-4 w-4 text-[#183B56]" />
        <h2 className="text-[16px] font-semibold text-[#182230]">
          Read-Only Frontend Configuration
        </h2>
      </div>
      <p className="mt-1 text-[13px] text-[#64748B]">
        Environment secrets, API keys, and authentication tokens are never exposed in the UI.
      </p>
      <div className="mt-4 grid grid-cols-1 gap-3 text-[13px] sm:grid-cols-2">
        <div className="rounded-lg bg-[#F7F8FA] p-3">
          <div className="text-[11px] text-[#64748B]">Configured FastAPI Base URL</div>
          <div className="mt-0.5 font-mono text-[#182230]">{API_BASE_URL}</div>
        </div>
        <div className="rounded-lg bg-[#F7F8FA] p-3">
          <div className="text-[11px] text-[#64748B]">Configuration Policy</div>
          <div className="mt-0.5 font-medium text-[#182230]">Read-Only Operations Mode</div>
        </div>
      </div>
    </div>
  );
}
