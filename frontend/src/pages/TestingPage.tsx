import { useState } from "react";
import { Play } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { StatusBadge } from "@/components/common/StatusBadge";
import { LeadStatusBadge } from "@/components/crm/LeadStatusBadge";
import { useAuditLogs, useScenarios } from "@/hooks/useScenarios";
import { useOutcomes } from "@/hooks/useLiveCalls";
import { systemService } from "@/services/systemService";
import { ApiError } from "@/services/apiClient";
import type { ScenarioRunResponse } from "@/types/api";
import { formatIST } from "@/lib/formatters";

export function TestingPage() {
  const { data: scenarios = [], isLoading, error, refetch } = useScenarios();
  const { data: audit } = useAuditLogs(25);
  const { data: outcomes = [] } = useOutcomes(25);

  const [runningId, setRunningId] = useState<string | null>(null);
  const [results, setResults] = useState<Record<string, ScenarioRunResponse>>({});

  async function executeScenario(scenarioId: string) {
    setRunningId(scenarioId);
    try {
      const res = await systemService.runScenario(scenarioId);
      setResults((prev) => ({ ...prev, [scenarioId]: res }));
      toast.success(`Scenario ${scenarioId} completed (${res.interest})`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.detail : `Scenario ${scenarioId} failed`);
    } finally {
      setRunningId(null);
    }
  }

  const passedCount = Object.values(results).filter((r) => r.status !== "FAILED").length;
  const notRunCount = Math.max(0, scenarios.length - Object.keys(results).length);
  const failedCount = Object.values(results).filter((r) => r.status === "FAILED").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Testing & Compliance Audit"
        subtitle="Execute local synthetic compliance scenarios and inspect ingestion, quarantine, and call outcome logs."
      />

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-[10px] border border-[#E7E5E0] bg-white px-4 py-3">
          <div className="text-[11px] text-[#5B616E]">Passing (Session)</div>
          <div className="mt-0.5 text-[20px] font-semibold text-[#146C43] tabular-nums">{passedCount}</div>
        </div>
        <div className="rounded-[10px] border border-[#E7E5E0] bg-white px-4 py-3">
          <div className="text-[11px] text-[#5B616E]">Not Run / Pending</div>
          <div className="mt-0.5 text-[20px] font-semibold text-[#9A5B13] tabular-nums">{notRunCount}</div>
        </div>
        <div className="rounded-[10px] border border-[#E7E5E0] bg-white px-4 py-3">
          <div className="text-[11px] text-[#5B616E]">Failed (Session)</div>
          <div className="mt-0.5 text-[20px] font-semibold text-[#B42318] tabular-nums">{failedCount}</div>
        </div>
        <div className="rounded-[10px] border border-[#E7E5E0] bg-white px-4 py-3">
          <div className="text-[11px] text-[#5B616E]">Quarantined Rows</div>
          <div className="mt-0.5 text-[20px] font-semibold text-[#141619] tabular-nums">
            {audit?.rejected_rows?.length ?? 0}
          </div>
        </div>
      </div>

      {/* 25 Call Scenarios */}
      <section className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
        <h2 className="mb-4 text-[17px] font-semibold text-[#182230]">
          25 Synthetic Call Scenarios
        </h2>
        {error && <ErrorState message={(error as Error).message} onRetry={() => refetch()} />}
        {isLoading ? (
          <LoadingState label="Loading scenarios..." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[780px] text-left text-[13px]">
              <thead>
                <tr className="border-b border-[#E5EAF0] bg-[#F7F8FA] text-[12px] font-medium text-[#64748B]">
                  <th className="px-3 py-2.5">Scenario ID</th>
                  <th className="px-3 py-2.5">Category</th>
                  <th className="px-3 py-2.5">Customer Behaviour</th>
                  <th className="px-3 py-2.5">Expected Agent Action</th>
                  <th className="px-3 py-2.5">Status</th>
                  <th className="px-3 py-2.5 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAF0]">
                {scenarios.map((sc) => {
                  const res = results[sc.scenario_id];
                  const isRunning = runningId === sc.scenario_id;
                  return (
                    <tr key={sc.scenario_id} className="align-top">
                      <td className="px-3 py-3 font-mono text-[12px] font-semibold text-[#183B56]">
                        {sc.scenario_id}
                      </td>
                      <td className="px-3 py-3 text-[#64748B]">{sc.category}</td>
                      <td className="px-3 py-3 text-[#182230]">
                        <div>{sc.customer_behavior}</div>
                        {res && (
                          <div className="mt-2 rounded-lg border border-[#BCE3DF] bg-[#F0FDFA] p-2.5 text-[12px]">
                            <div className="font-semibold text-[#168C83]">
                              Agent ({res.language}):
                            </div>
                            <div className="mt-0.5 text-[#182230]">{res.agent_response}</div>
                          </div>
                        )}
                      </td>
                      <td className="px-3 py-3 text-[#64748B]">{sc.expected_agent_behavior}</td>
                      <td className="px-3 py-3">
                        {res ? (
                          <div className="flex flex-col gap-1">
                            <StatusBadge value={res.status} />
                            <LeadStatusBadge status={res.interest} />
                          </div>
                        ) : (
                          <span className="text-[12px] text-[#94A3B8]">Not Run</span>
                        )}
                      </td>
                      <td className="px-3 py-3 text-right">
                        <button
                          type="button"
                          disabled={isRunning}
                          onClick={() => executeScenario(sc.scenario_id)}
                          className="inline-flex items-center gap-1 rounded-lg bg-[#183B56] px-3 py-1.5 text-[12px] font-medium text-white hover:bg-[#14243A] disabled:opacity-50"
                        >
                          <Play className="h-3 w-3" />
                          {isRunning ? "Running..." : "Execute Test"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {/* Audit Tables */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-[#E5EAF0] bg-white p-5">
          <h2 className="mb-3 text-[16px] font-semibold text-[#182230]">Recent Ingestion Events</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12px]">
              <thead>
                <tr className="border-b border-[#E5EAF0] text-[#64748B]">
                  <th className="pb-2 pr-3">File</th>
                  <th className="pb-2 pr-3">Inserted</th>
                  <th className="pb-2 pr-3">Rejected</th>
                  <th className="pb-2">Time</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#E5EAF0]">
                {(audit?.ingestion_events || []).slice(0, 10).map((ie) => (
                  <tr key={ie.event_id}>
                    <td className="py-2 pr-3 font-medium text-[#182230]">{ie.source_file}</td>
                    <td className="py-2 pr-3 text-[#16845B]">{ie.inserted}</td>
                    <td className="py-2 pr-3 text-[#C94A4A]">{ie.rejected}</td>
                    <td className="py-2 text-[#64748B]">{formatIST(ie.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-xl border border-[#E5EAF0] bg-white p-5">
          <h2 className="mb-3 text-[16px] font-semibold text-[#182230]">
            Rejected / Quarantined Records ({audit?.rejected_rows.length ?? 0})
          </h2>
          {(audit?.rejected_rows.length ?? 0) === 0 ? (
            <p className="text-[13px] text-[#64748B]">No quarantined CRM rows recorded.</p>
          ) : (
            <div className="space-y-2 text-[12px]">
              {audit?.rejected_rows.map((rr) => (
                <div key={rr.row_id} className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-2.5">
                  <div className="font-semibold text-[#991B1B]">{rr.lead_id} · {rr.rejection_reason}</div>
                  <div className="text-[#7F1D1D]">{rr.source_file}</div>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Call Outcome History */}
      <section className="rounded-xl border border-[#E5EAF0] bg-white p-5">
        <h2 className="mb-3 text-[16px] font-semibold text-[#182230]">Recent Call Outcome History</h2>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-[12px]">
            <thead>
              <tr className="border-b border-[#E5EAF0] text-[#64748B]">
                <th className="pb-2 pr-3">Attempt ID</th>
                <th className="pb-2 pr-3">Lead</th>
                <th className="pb-2 pr-3">Status</th>
                <th className="pb-2 pr-3">Interest</th>
                <th className="pb-2 pr-3">Summary</th>
                <th className="pb-2">Time</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5EAF0]">
              {outcomes.slice(0, 12).map((o) => (
                <tr key={o.attempt_id}>
                  <td className="py-2 pr-3 font-mono text-[#183B56]">{o.attempt_id}</td>
                  <td className="py-2 pr-3 text-[#182230]">{o.lead_id}</td>
                  <td className="py-2 pr-3"><StatusBadge value={o.status} /></td>
                  <td className="py-2 pr-3"><LeadStatusBadge status={o.interest} /></td>
                  <td className="py-2 pr-3 text-[#64748B]">{o.summary || "—"}</td>
                  <td className="py-2 text-[#64748B]">{formatIST(o.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
