import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { LeadFilters, type LeadFilterState } from "@/components/crm/LeadFilters";
import { LeadsTable, type LeadSortField, type SortDir } from "@/components/crm/LeadsTable";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { Button, Panel } from "@/components/ui/primitives";
import { useLeads } from "@/hooks/useLeads";
import { useSystemHealth, useSystemStatus } from "@/hooks/useSystemHealth";
import { computeLeadKpiSummary } from "@/lib/eligibility";

export function LeadsPage() {
  const [searchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") || "";

  const { data: leads = [], isLoading, error, refetch, isFetching } = useLeads();
  const [page, setPage] = useState(1);
  const [sortField, setSortField] = useState<LeadSortField>("activity");
  const [sortDir, setSortDir] = useState<SortDir>("desc");
  const [filters, setFilters] = useState<LeadFilterState>({
    search: initialQuery,
    interest: "ALL",
    consent: "ALL",
    location: "ALL",
    language: "ALL",
    source: "ALL",
  });

  useEffect(() => {
    const q = searchParams.get("q");
    if (q !== null) {
      setFilters((prev) => ({ ...prev, search: q }));
      setPage(1);
    }
  }, [searchParams]);

  const locations = useMemo(
    () => Array.from(new Set(leads.map((l) => l.preferred_location).filter(Boolean) as string[])).sort(),
    [leads]
  );
  const languages = useMemo(
    () => Array.from(new Set(leads.map((l) => l.preferred_language).filter(Boolean) as string[])).sort(),
    [leads]
  );
  const sources = useMemo(
    () => Array.from(new Set(leads.map((l) => l.lead_source).filter(Boolean) as string[])).sort(),
    [leads]
  );

  const filteredAndSorted = useMemo(() => {
    const q = filters.search.trim().toLowerCase();
    const list = leads.filter((l) => {
      if (q && !l.name.toLowerCase().includes(q) && !l.lead_id.toLowerCase().includes(q)) return false;
      if (filters.interest !== "ALL" && (l.interest_status || "").toUpperCase() !== filters.interest) return false;
      if (filters.consent !== "ALL" && (l.consent_status || "").toUpperCase() !== filters.consent) return false;
      if (filters.location !== "ALL" && l.preferred_location !== filters.location) return false;
      if (filters.language !== "ALL" && l.preferred_language !== filters.language) return false;
      if (filters.source !== "ALL" && l.lead_source !== filters.source) return false;
      return true;
    });

    const dir = sortDir === "asc" ? 1 : -1;
    return [...list].sort((a, b) => {
      if (sortField === "name") return a.name.localeCompare(b.name) * dir;
      if (sortField === "consent") return (a.consent_status || "").localeCompare(b.consent_status || "") * dir;
      if (sortField === "interest") return (a.interest_status || "").localeCompare(b.interest_status || "") * dir;
      const ta = a.last_call_at || a.updated_at || "";
      const tb = b.last_call_at || b.updated_at || "";
      return ta.localeCompare(tb) * dir;
    });
  }, [leads, filters, sortField, sortDir]);

  function handleSort(field: LeadSortField) {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir(field === "activity" ? "desc" : "asc");
    }
    setPage(1);
  }

  const { data: health } = useSystemHealth();
  const { data: sysStatus } = useSystemStatus();

  const kpi = computeLeadKpiSummary(leads, {
    liveDialAllowed: health?.live_dial_allowed,
    credentialsConfigured: sysStatus?.telephony?.credentials_configured,
    consentMaxAgeDays: sysStatus?.consent_policy?.max_age_days,
  });

  return (
    <div className="space-y-5">
      <PageHeader
        title="Leads & CRM"
        subtitle="Manage enquiries, consent eligibility, DND suppression, and purchase intent."
        actions={
          <Button
            type="button"
            variant="secondary"
            onClick={() => refetch()}
            disabled={isFetching}
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        }
      />

      {error && (
        <ErrorState
          title="Could not load CRM leads"
          message={(error as Error).message}
          onRetry={() => refetch()}
        />
      )}

      {/* Compact CRM Summary Strip */}
      <Panel>
        <div className="grid grid-cols-2 divide-y divide-[#E7E5E0] sm:grid-cols-3 lg:grid-cols-6 lg:divide-x lg:divide-y-0">
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">Total Leads</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#141619] tabular-nums">{kpi.totalLeads}</div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">Consent Granted</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#0F5C4D] tabular-nums">{kpi.consentGrantedCount}</div>
            <div className="text-[10px] text-[#8A909B]">GRANTED & not DND</div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">Live PSTN Eligible</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#141619] tabular-nums">
              {health?.live_dial_allowed ? kpi.liveEligibleCount : "Disabled"}
            </div>
            <div className="text-[10px] text-[#8A909B]">
              {health?.live_dial_allowed ? "10-point verified" : "LIVE_DIAL_ALLOWED=false"}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">High Intent (Hot)</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#146C43] tabular-nums">{kpi.hotCount}</div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">Suppressed / DND</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#B42318] tabular-nums">{kpi.suppressedOrDndCount}</div>
          </div>
          <div className="px-4 py-3">
            <div className="text-[11px] text-[#5B616E]">Synthetic Preview</div>
            <div className="mt-0.5 text-[18px] font-semibold text-[#9A5B13] tabular-nums">{kpi.syntheticPreviewCount}</div>
          </div>
        </div>
      </Panel>

      <LeadFilters
        filters={filters}
        onChange={(next) => {
          setFilters(next);
          setPage(1);
        }}
        locations={locations}
        languages={languages}
        sources={sources}
      />

      {isLoading ? (
        <LoadingState label="Loading CRM directory..." />
      ) : (
        <LeadsTable
          leads={filteredAndSorted}
          page={page}
          pageSize={15}
          onPageChange={setPage}
          sortField={sortField}
          sortDir={sortDir}
          onSort={handleSort}
        />
      )}
    </div>
  );
}
