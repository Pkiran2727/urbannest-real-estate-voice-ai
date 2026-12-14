import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";

export interface BreadcrumbItem {
  label: string;
  to?: string;
}

export function Breadcrumbs({ items }: { items: BreadcrumbItem[] }) {
  return (
    <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-[13px] text-[#64748B]">
      {items.map((item, idx) => (
        <div key={`${idx}-${item.label}`} className="flex items-center gap-1.5">
          {idx > 0 && <ChevronRight className="h-3.5 w-3.5 text-[#94A3B8]" />}
          {item.to ? (
            <Link to={item.to} className="hover:text-[#182230] transition-colors">
              {item.label}
            </Link>
          ) : (
            <span className="font-medium text-[#182230]">{item.label}</span>
          )}
        </div>
      ))}
    </nav>
  );
}
