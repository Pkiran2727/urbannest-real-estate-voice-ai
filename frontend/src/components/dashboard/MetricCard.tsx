import type { LucideIcon } from "lucide-react";
import { cn } from "@/lib/utils";

interface MetricCardProps {
  title: string;
  value: number | string;
  description: string;
  icon: LucideIcon;
  accent?: "navy" | "teal" | "success" | "warning" | "info" | "danger";
}

const ACCENT_CLASSES = {
  navy: "bg-[#183B56]/10 text-[#183B56]",
  teal: "bg-[#168C83]/10 text-[#168C83]",
  success: "bg-[#16845B]/10 text-[#16845B]",
  warning: "bg-[#D99224]/10 text-[#D99224]",
  info: "bg-[#4779B8]/10 text-[#4779B8]",
  danger: "bg-[#C94A4A]/10 text-[#C94A4A]",
};

export function MetricCard({
  title,
  value,
  description,
  icon: Icon,
  accent = "navy",
}: MetricCardProps) {
  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-[12px] font-medium text-[#64748B]">{title}</p>
          <p className="mt-2 text-[28px] font-semibold tracking-tight text-[#182230]">
            {value}
          </p>
        </div>
        <div className={cn("flex h-10 w-10 items-center justify-center rounded-lg", ACCENT_CLASSES[accent])}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
      <p className="mt-2 text-[12px] text-[#64748B]">{description}</p>
    </div>
  );
}
