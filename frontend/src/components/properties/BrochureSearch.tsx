import { useState } from "react";
import { FileText, Search } from "lucide-react";
import { propertyService } from "@/services/propertyService";
import { ApiError } from "@/services/apiClient";
import type { BrochureSearchResult } from "@/types/property";
import { ErrorState } from "@/components/common/ErrorState";

const EXAMPLE_QUERIES = [
  "What amenities are available in Kokapet?",
  "Which projects offer 3 BHK?",
  "Explain the location advantages of Narsingi.",
  "What does the brochure say about amenities?",
];

export function BrochureSearch() {
  const [query, setQuery] = useState(EXAMPLE_QUERIES[0]);
  const [results, setResults] = useState<BrochureSearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searched, setSearched] = useState(false);

  async function runSearch(q: string) {
    const trimmed = q.trim();
    if (!trimmed) return;
    setLoading(true);
    setError(null);
    setSearched(true);
    try {
      const res = await propertyService.searchBrochures(trimmed, 4);
      setResults(res.results || []);
    } catch (err) {
      setError(err instanceof ApiError ? err.detail : "Brochure search failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <h2 className="text-[17px] font-semibold text-[#182230]">Ask about UrbanNest projects</h2>
      <p className="mt-1 text-[12px] text-[#64748B]">
        Semantic search over indexed PDF brochures in Qdrant. Live pricing & inventory always come from SQLite.
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          runSearch(query);
        }}
        className="mt-4 flex flex-col gap-2 sm:flex-row"
      >
        <div className="relative flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="h-10 w-full rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] pl-9 pr-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:bg-white focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={loading}
          className="rounded-lg bg-[#183B56] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#14243A] disabled:opacity-50"
        >
          {loading ? "Searching..." : "Search Brochures"}
        </button>
      </form>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {EXAMPLE_QUERIES.map((ex) => (
          <button
            key={ex}
            type="button"
            onClick={() => {
              setQuery(ex);
              runSearch(ex);
            }}
            className="rounded-full border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1 text-[11px] font-medium text-[#64748B] hover:border-[#168C83] hover:text-[#182230]"
          >
            {ex}
          </button>
        ))}
      </div>

      {error && (
        <div className="mt-4">
          <ErrorState message={error} />
        </div>
      )}

      {searched && !loading && !error && (
        <div className="mt-4 space-y-3">
          {results.length === 0 ? (
            <p className="text-[13px] text-[#64748B]">No brochure passages matched that query.</p>
          ) : (
            results.map((r, i) => (
              <div key={i} className="rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] p-4">
                <div className="flex items-center gap-2 text-[12px] font-semibold text-[#183B56]">
                  <FileText className="h-4 w-4 text-[#168C83]" />
                  <span>{r.source_file || "Brochure"}</span>
                  {r.page != null && <span className="text-[#64748B]">· Page {r.page}</span>}
                </div>
                <p className="mt-1.5 text-[13px] leading-relaxed text-[#182230]">{r.text}</p>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  );
}
