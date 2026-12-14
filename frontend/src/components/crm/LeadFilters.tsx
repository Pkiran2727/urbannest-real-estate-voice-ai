import { Search, X } from "lucide-react";
import { Input, Panel, Select } from "@/components/ui/primitives";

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
    <Panel className="p-3.5">
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-7">
        <div className="relative lg:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#8A909B]" />
          <Input
            type="text"
            value={filters.search}
            onChange={(e) => update("search", e.target.value)}
            placeholder="Search name or Lead ID..."
            aria-label="Search customer name or Lead ID"
            className="pl-8"
          />
        </div>

        <Select
          aria-label="Filter by interest"
          value={filters.interest}
          onChange={(e) => update("interest", e.target.value)}
        >
          <option value="ALL">All Interest</option>
          <option value="HOT">Hot</option>
          <option value="WARM">Warm</option>
          <option value="COLD">Cold</option>
          <option value="CALLBACK">Callback</option>
          <option value="NOT_INTERESTED">Not Interested</option>
          <option value="DO_NOT_CALL">Do Not Call</option>
          <option value="NOT_ASSESSED">Not Assessed</option>
        </Select>

        <Select
          aria-label="Filter by consent"
          value={filters.consent}
          onChange={(e) => update("consent", e.target.value)}
        >
          <option value="ALL">All Consent</option>
          <option value="GRANTED">Granted</option>
          <option value="UNKNOWN">Unknown</option>
          <option value="WITHDRAWN">Withdrawn</option>
        </Select>

        <Select
          aria-label="Filter by location"
          value={filters.location}
          onChange={(e) => update("location", e.target.value)}
        >
          <option value="ALL">All Locations</option>
          {locations.map((loc) => (
            <option key={loc} value={loc}>
              {loc}
            </option>
          ))}
        </Select>

        <Select
          aria-label="Filter by language"
          value={filters.language}
          onChange={(e) => update("language", e.target.value)}
        >
          <option value="ALL">All Languages</option>
          {languages.map((lang) => (
            <option key={lang} value={lang}>
              {lang}
            </option>
          ))}
        </Select>

        <Select
          aria-label="Filter by lead source"
          value={filters.source}
          onChange={(e) => update("source", e.target.value)}
        >
          <option value="ALL">All Sources</option>
          {sources.map((src) => (
            <option key={src} value={src}>
              {src}
            </option>
          ))}
        </Select>
      </div>

      {hasActive && (
        <div className="mt-2.5 flex justify-end">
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
            className="inline-flex items-center gap-1 text-[12px] font-medium text-[#5B616E] hover:text-[#141619]"
          >
            <X className="h-3.5 w-3.5" />
            Reset filters
          </button>
        </div>
      )}
    </Panel>
  );
}
