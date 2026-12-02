import { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { RefreshCw, Users, Flame, Sparkles, PhoneForwarded, PhoneOff } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { MetricCard } from "@/components/dashboard/MetricCard";
import { LeadFilters, type LeadFilterState } from "@/components/crm/LeadFilters";
import { LeadsTable } from "@/components/crm/LeadsTable";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { useLeads } from "@/hooks/useLeads";

export function LeadsPage() {
  const [searchParams] = useSearchParams();
  const initialQuery = searchParams.get("q") || "";

  const { data: leads = [], isLoading, error, refetch, isFetching } = useLeads();
  const [page, setPage] = useState(1);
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

  const filtered = useMemo(() => {
    const q = filters.search.trim().toLowerCase();
    return leads.filter((l) => {
      if (q && !l.name.toLowerCase().includes(q) && !l.lead_id.toLowerCase().includes(q)) return false;
      if (filters.interest !== "ALL" && (l.interest_status || "").toUpperCase() !== filters.interest) return false;
      if (filters.consent !== "ALL" && (l.consent_status || "").toUpperCase() !== filters.consent) return false;
      if (filters.location !== "ALL" && l.preferred_location !== filters.location) return false;
      if (filters.language !== "ALL" && l.preferred_language !== filters.language) return false;
      if (filters.source !== "ALL" && l.lead_source !== filters.source) return false;
      return true;
    });
  }, [leads, filters]);

  const hotCount = leads.filter((l) => l.interest_status === "HOT").length;
  const warmCount = leads.filter((l) => l.interest_status === "WARM").length;
  const callbackCount = leads.filter((l) => l.interest_status === "CALLBACK" || l.lead_status === "CALLBACK").length;
  const suppressedCount = leads.filter((l) => l.suppressed === 1 || l.do_not_call === 1).length;

  return (
    <div>
      <PageHeader
        title="Leads & Customer Relationship Management"
        subtitle="Manage enquiries, review conversations and track property purchase intent."
        actions={
          <button
            type="button"
            onClick={() => refetch()}
            disabled={isFetching}
            className="inline-flex items-center gap-2 rounded-lg bg-[#183B56] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#14243A] disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
            Refresh Leads
          </button>
        }
      />

      {error && (
        <div className="mb-6">
          <ErrorState message={(error as Error).message} onRetry={() => refetch()} />
        </div>
      )}

      {/* KPI Summary */}
      <div className="mb-6 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard title="Total Leads" value={leads.length} description="CRM records" icon={Users} accent="navy" />
        <MetricCard title="Hot Prospects" value={hotCount} description="Site visit / high intent" icon={Flame} accent="success" />
        <MetricCard title="Warm Prospects" value={warmCount} description="Qualified interest" icon={Sparkles} accent="warning" />
        <MetricCard title="Callbacks" value={callbackCount} description="Pending follow-ups" icon={PhoneForwarded} accent="info" />
        <MetricCard title="Suppressed Leads" value={suppressedCount} description="DND / opted out" icon={PhoneOff} accent="danger" />
      </div>

      {/* Filters */}
      <div className="mb-6">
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
      </div>

      {/* Table */}
      {isLoading ? (
        <LoadingState label="Loading CRM leads..." />
      ) : (
        <LeadsTable leads={filtered} page={page} pageSize={15} onPageChange={setPage} />
      )}
    </div>
  );
}
