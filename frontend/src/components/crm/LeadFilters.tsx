import { Search, X } from "lucide-react";

export interface LeadFilterState {
  search: string;
  interest: string;
  consent: string;
  location: string;
  language: string;
  source: string;
}

interface LeadFiltersProps {
  filters: LeadFilterState;
  onChange: (next: LeadFilterState) => void;
  locations: string[];
  languages: string[];
  sources: string[];
}

export function LeadFilters({
  filters,
  onChange,
  locations,
  languages,
  sources,
}: LeadFiltersProps) {
  const update = (key: keyof LeadFilterState, value: string) =>
    onChange({ ...filters, [key]: value });

  const hasActive =
    filters.search ||
    filters.interest !== "ALL" ||
    filters.consent !== "ALL" ||
    filters.location !== "ALL" ||
    filters.language !== "ALL" ||
    filters.source !== "ALL";

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-4 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
          <input
            type="text"
            value={filters.search}
            onChange={(e) => update("search", e.target.value)}
            placeholder="Search customer name or Lead ID..."
            className="h-9 w-full rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] pl-9 pr-3 text-[13px] text-[#182230] placeholder:text-[#94A3B8] focus:border-[#183B56] focus:bg-white focus:outline-none"
          />
        </div>

        <select
          aria-label="Filter by interest"
          value={filters.interest}
          onChange={(e) => update("interest", e.target.value)}
          className="h-9 rounded-lg border border-[#E5EAF0] bg-white px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
        >
          <option value="ALL">All Interest</option>
          <option value="HOT">Hot</option>
          <option value="WARM">Warm</option>
          <option value="COLD">Cold</option>
          <option value="CALLBACK">Callback</option>
          <option value="NOT_INTERESTED">Not Interested</option>
          <option value="DO_NOT_CALL">Do Not Call</option>
          <option value="NOT_ASSESSED">Not Assessed</option>
        </select>

        <select
          aria-label="Filter by consent"
          value={filters.consent}
          onChange={(e) => update("consent", e.target.value)}
          className="h-9 rounded-lg border border-[#E5EAF0] bg-white px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
        >
          <option value="ALL">All Consent</option>
          <option value="GRANTED">Granted</option>
          <option value="UNKNOWN">Unknown</option>
          <option value="WITHDRAWN">Withdrawn</option>
        </select>

        <select
          aria-label="Filter by location"
          value={filters.location}
          onChange={(e) => update("location", e.target.value)}
          className="h-9 rounded-lg border border-[#E5EAF0] bg-white px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
        >
          <option value="ALL">All Locations</option>
          {locations.map((loc) => (
            <option key={loc} value={loc}>
              {loc}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by language"
          value={filters.language}
          onChange={(e) => update("language", e.target.value)}
          className="h-9 rounded-lg border border-[#E5EAF0] bg-white px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
        >
          <option value="ALL">All Languages</option>
          {languages.map((lang) => (
            <option key={lang} value={lang}>
              {lang}
            </option>
          ))}
        </select>
      </div>

      {sources.length > 0 && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-[#E5EAF0] pt-3">
          <div className="flex items-center gap-2">
            <span className="text-[12px] font-medium text-[#64748B]">Lead Source:</span>
            <select
              aria-label="Filter by lead source"
              value={filters.source}
              onChange={(e) => update("source", e.target.value)}
              className="h-8 rounded-lg border border-[#E5EAF0] bg-white px-2.5 text-[12px] text-[#182230] focus:border-[#183B56] focus:outline-none"
            >
              <option value="ALL">All Sources</option>
              {sources.map((src) => (
                <option key={src} value={src}>
                  {src}
                </option>
              ))}
            </select>
          </div>
          {hasActive && (
            <button
              type="button"
              onClick={() =>
                onChange({
                  search: "",
                  interest: "ALL",
                  consent: "ALL",
                  location: "ALL",
                  language: "ALL",
                  source: "ALL",
                })
              }
              className="inline-flex items-center gap-1 text-[12px] font-medium text-[#64748B] hover:text-[#182230]"
            >
              <X className="h-3.5 w-3.5" />
              Clear filters
            </button>
          )}
        </div>
      )}
    </div>
  );
}
