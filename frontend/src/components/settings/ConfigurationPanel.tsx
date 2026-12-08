import { Lock } from "lucide-react";
import { API_BASE_URL } from "@/services/apiClient";
import type { SystemStatusResponse } from "@/types/api";
import { Panel } from "@/components/ui/primitives";

export function ConfigurationPanel({ status }: { status?: SystemStatusResponse }) {
  return (
    <Panel className="p-5">
      <div className="flex items-center gap-2">
        <Lock className="h-4 w-4 text-[#0F5C4D]" />
        <h2 className="text-[15px] font-semibold text-[#141619]">
          Configuration & Consent Policy
        </h2>
      </div>
      <p className="mt-1 text-[12px] text-[#5B616E]">
        Environment secrets, API keys, and authentication tokens are never exposed in the UI.
      </p>
      <div className="mt-4 grid grid-cols-1 gap-3 text-[13px] sm:grid-cols-3">
        <div className="rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] p-3">
          <div className="text-[11px] text-[#5B616E]">Configured FastAPI Base URL</div>
          <div className="mt-0.5 truncate font-mono text-[12px] text-[#141619]">{API_BASE_URL}</div>
        </div>
        <div className="rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] p-3">
          <div className="text-[11px] text-[#5B616E]">Consent Validity Window</div>
          <div className="mt-0.5 font-medium text-[#141619] tabular-nums">
            {status?.consent_policy?.max_age_days ?? 365} days
          </div>
        </div>
        <div className="rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] p-3">
          <div className="text-[11px] text-[#5B616E]">Policy Basis</div>
          <div className="mt-0.5 text-[12px] text-[#141619]">
            {status?.consent_policy?.policy_note || "UrbanNest application policy (requires compliance approval)"}
          </div>
        </div>
      </div>
    </Panel>
  );
}
