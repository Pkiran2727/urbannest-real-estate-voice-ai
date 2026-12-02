import { X } from "lucide-react";
import { useProjectDetail } from "@/hooks/useProjects";
import { LoadingState } from "@/components/common/LoadingState";
import { ErrorState } from "@/components/common/ErrorState";
import { formatIST } from "@/lib/formatters";

export function PropertyDetails({
  projectName,
  onClose,
}: {
  projectName: string | null;
  onClose: () => void;
}) {
  const { data, isLoading, error } = useProjectDetail(projectName);

  if (!projectName) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/45 p-4">
      <div className="max-h-[88vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-[#E5EAF0] bg-white p-6 shadow-2xl">
        <div className="flex items-start justify-between border-b border-[#E5EAF0] pb-4">
          <div>
            <h2 className="text-[20px] font-semibold text-[#182230]">{projectName}</h2>
            <p className="text-[13px] text-[#64748B]">
              Structured SQLite Ground Truth Inventory & Pricing
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close project details"
            className="rounded-lg p-1.5 text-[#64748B] hover:bg-[#F7F8FA] hover:text-[#182230]"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5">
          {isLoading ? (
            <LoadingState label="Loading project ground truth..." />
          ) : error ? (
            <ErrorState message={(error as Error).message} />
          ) : data ? (
            <div className="space-y-5 text-[13px]">
              <p className="text-[14px] text-[#182230]">{data.project.description}</p>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                <div className="rounded-lg bg-[#F7F8FA] p-3">
                  <div className="text-[11px] text-[#64748B]">Location</div>
                  <div className="mt-0.5 font-semibold text-[#182230]">
                    {data.project.location}, {data.project.city}
                  </div>
                </div>
                <div className="rounded-lg bg-[#F7F8FA] p-3">
                  <div className="text-[11px] text-[#64748B]">Base Price</div>
                  <div className="mt-0.5 font-semibold text-[#183B56]">
                    ₹{data.project.base_price_lakh} Lakhs
                  </div>
                </div>
                <div className="rounded-lg bg-[#F7F8FA] p-3">
                  <div className="text-[11px] text-[#64748B]">Possession</div>
                  <div className="mt-0.5 font-semibold text-[#182230]">{data.project.possession}</div>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-[14px] font-semibold text-[#182230]">Unit Availability</h3>
                <div className="overflow-x-auto rounded-lg border border-[#E5EAF0]">
                  <table className="w-full text-left text-[12px]">
                    <thead className="bg-[#F7F8FA] text-[#64748B]">
                      <tr>
                        <th className="px-3 py-2">Unit Type</th>
                        <th className="px-3 py-2">Status</th>
                        <th className="px-3 py-2">Units</th>
                        <th className="px-3 py-2">Price Range</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#E5EAF0]">
                      {data.units_summary.map((u, idx) => (
                        <tr key={`${u.unit_type}-${u.status}-${idx}`}>
                          <td className="px-3 py-2 font-medium text-[#182230]">{u.unit_type}</td>
                          <td className="px-3 py-2">{u.status}</td>
                          <td className="px-3 py-2">{u.count}</td>
                          <td className="px-3 py-2">
                            ₹{u.min_price}L – ₹{u.max_price}L
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div className="rounded-lg border border-[#E5EAF0] p-3.5">
                  <div className="font-semibold text-[#182230]">Amenities</div>
                  <p className="mt-1 text-[#64748B]">
                    {data.project.amenities.replace(/;/g, " · ")}
                  </p>
                </div>
                <div className="rounded-lg border border-[#E5EAF0] p-3.5">
                  <div className="font-semibold text-[#182230]">Nearby Landmarks</div>
                  <p className="mt-1 text-[#64748B]">
                    {data.project.nearby.replace(/;/g, " · ")}
                  </p>
                </div>
              </div>

              {data.recent_pricing.length > 0 && (
                <div>
                  <h3 className="mb-2 text-[14px] font-semibold text-[#182230]">Recent Pricing Ledger</h3>
                  <div className="space-y-1.5 text-[12px] text-[#64748B]">
                    {data.recent_pricing.slice(0, 5).map((p) => (
                      <div key={p.pricing_id} className="flex justify-between rounded bg-[#F7F8FA] px-3 py-1.5">
                        <span>{p.unit_type} ({formatIST(p.effective_date)})</span>
                        <span className="font-semibold text-[#182230]">₹{p.price}L</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
