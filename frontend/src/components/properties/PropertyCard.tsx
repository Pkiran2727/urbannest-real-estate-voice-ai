import { Building2, Calendar, MapPin } from "lucide-react";
import type { Project } from "@/types/property";
import { StatusBadge } from "@/components/common/StatusBadge";

export function PropertyCard({
  project,
  onSelect,
}: {
  project: Project;
  onSelect: (project: Project) => void;
}) {
  return (
    <button
      type="button"
      onClick={() => onSelect(project)}
      className="group flex flex-col justify-between rounded-[12px] border border-[#E7E5E0] bg-white p-5 text-left shadow-[0_1px_2px_rgba(15,23,42,0.04)] transition-all hover:border-[#0F5C4D] hover:shadow-[0_2px_8px_rgba(15,23,42,0.06)]"
    >
      <div className="space-y-3">
        <div className="flex items-center justify-between gap-2">
          <span className="inline-flex items-center gap-1.5 rounded-[6px] bg-[#ECF5F3] px-2.5 py-0.5 text-[11px] font-medium text-[#0F5C4D]">
            <Building2 className="h-3 w-3" />
            {project.property_type}
          </span>
          <StatusBadge value={project.status.replace(/_/g, " ")} />
        </div>

        <div>
          <h3 className="text-[17px] font-semibold tracking-tight text-[#141619] group-hover:text-[#0F5C4D]">
            {project.project_name}
          </h3>
          <div className="mt-1 flex items-center gap-1 text-[12px] text-[#5B616E]">
            <MapPin className="h-3.5 w-3.5 text-[#8A909B]" />
            {project.location}, {project.city}
          </div>
        </div>

        <div className="rounded-[8px] bg-[#FAF9F6] px-3 py-2 text-[12px] text-[#141619] border border-[#E7E5E0]">
          Configurations: <span className="font-medium">{project.configurations}</span>
        </div>

        <p className="line-clamp-2 text-[12px] leading-relaxed text-[#5B616E]">
          {project.description}
        </p>
      </div>

      <div className="mt-5 flex items-center justify-between border-t border-[#E7E5E0] pt-3.5">
        <div>
          <div className="text-[11px] text-[#8A909B]">Starting Price</div>
          <div className="text-[16px] font-semibold text-[#141619] tabular-nums">
            ₹{project.base_price_lakh} Lakhs
          </div>
        </div>
        <div className="text-right">
          <div className="text-[11px] text-[#8A909B]">Possession</div>
          <div className="inline-flex items-center gap-1 text-[12px] font-medium text-[#141619] tabular-nums">
            <Calendar className="h-3.5 w-3.5 text-[#8A909B]" />
            {project.possession}
          </div>
        </div>
      </div>
    </button>
  );
}
