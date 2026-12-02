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
      className="group flex flex-col overflow-hidden rounded-xl border border-[#E5EAF0] bg-white text-left shadow-[0_1px_2px_rgba(16,24,40,0.04)] transition-all hover:border-[#168C83] hover:shadow-md"
    >
      {/* Tasteful neutral property visual placeholder */}
      <div className="flex h-36 w-full items-center justify-between bg-[#14243A] px-5 text-white">
        <div>
          <span className="rounded-md bg-white/15 px-2 py-0.5 text-[11px] font-medium text-teal-200">
            {project.property_type}
          </span>
          <h3 className="mt-2 text-[18px] font-semibold tracking-tight group-hover:text-teal-200">
            {project.project_name}
          </h3>
        </div>
        <Building2 className="h-10 w-10 text-white/25" />
      </div>

      <div className="flex flex-1 flex-col justify-between p-5">
        <div className="space-y-2.5">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1 text-[13px] font-medium text-[#64748B]">
              <MapPin className="h-3.5 w-3.5 text-[#168C83]" />
              {project.location}, {project.city}
            </span>
            <StatusBadge value={project.status.replace(/_/g, " ")} />
          </div>

          <div className="text-[13px] text-[#182230]">
            Configurations: <span className="font-medium">{project.configurations}</span>
          </div>

          <p className="line-clamp-2 text-[12px] text-[#64748B]">{project.description}</p>
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-[#E5EAF0] pt-3">
          <div>
            <div className="text-[11px] text-[#64748B]">Base Price</div>
            <div className="text-[16px] font-semibold text-[#183B56]">
              ₹{project.base_price_lakh} Lakhs
            </div>
          </div>
          <div className="text-right">
            <div className="text-[11px] text-[#64748B]">Possession</div>
            <div className="inline-flex items-center gap-1 text-[12px] font-medium text-[#182230]">
              <Calendar className="h-3.5 w-3.5 text-[#64748B]" />
              {project.possession}
            </div>
          </div>
        </div>
      </div>
    </button>
  );
}
