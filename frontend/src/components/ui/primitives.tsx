import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";
type ButtonSize = "sm" | "md";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
}

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary:
    "bg-[#0F5C4D] text-white hover:bg-[#0B473B] border border-transparent shadow-[0_1px_2px_rgba(15,23,42,0.06)]",
  secondary:
    "bg-white text-[#141619] hover:bg-[#F3F2EE] border border-[#E7E5E0] shadow-[0_1px_2px_rgba(15,23,42,0.03)]",
  ghost: "bg-transparent text-[#5B616E] hover:bg-[#F3F2EE] hover:text-[#141619] border border-transparent",
  danger: "bg-[#B42318] text-white hover:bg-[#912018] border border-transparent",
};

const BUTTON_SIZES: Record<ButtonSize, string> = {
  sm: "h-8 px-3 text-[12px] rounded-[6px]",
  md: "h-9 px-3.5 text-[13px] rounded-[8px]",
};

export function Button({
  variant = "secondary",
  size = "md",
  className,
  ...props
}: ButtonProps) {
  return (
    <button
      className={cn(
        "inline-flex items-center justify-center gap-1.5 font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0F5C4D] focus-visible:ring-offset-1 disabled:cursor-not-allowed disabled:opacity-45",
        BUTTON_VARIANTS[variant],
        BUTTON_SIZES[size],
        className
      )}
      {...props}
    />
  );
}

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "h-9 w-full rounded-[8px] border border-[#E7E5E0] bg-white px-3 text-[13px] text-[#141619] placeholder:text-[#8A909B] transition-colors focus:border-[#0F5C4D] focus:outline-none focus:ring-2 focus:ring-[#0F5C4D]/15 disabled:bg-[#F3F2EE] disabled:text-[#8A909B]",
        className
      )}
      {...props}
    />
  );
}

export function Select({ className, children, ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      className={cn(
        "h-9 rounded-[8px] border border-[#E7E5E0] bg-white px-2.5 text-[13px] text-[#141619] transition-colors focus:border-[#0F5C4D] focus:outline-none focus:ring-2 focus:ring-[#0F5C4D]/15 disabled:bg-[#F3F2EE] disabled:text-[#8A909B]",
        className
      )}
      {...props}
    >
      {children}
    </select>
  );
}

export function Panel({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <div
      className={cn(
        "rounded-[12px] border border-[#E7E5E0] bg-white shadow-[0_1px_2px_rgba(15,23,42,0.04)]",
        className
      )}
    >
      {children}
    </div>
  );
}

export function PanelHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E7E5E0] px-5 py-3.5">
      <div>
        <h2 className="text-[14px] font-semibold tracking-tight text-[#141619]">{title}</h2>
        {subtitle && <p className="mt-0.5 text-[12px] text-[#5B616E]">{subtitle}</p>}
      </div>
      {action && <div className="shrink-0">{action}</div>}
    </div>
  );
}
