import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Users,
  PhoneCall,
  Megaphone,
  Building2,
  FlaskConical,
  Settings,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useSystemHealth } from "@/hooks/useSystemHealth";

const PRIMARY_NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/leads", label: "Leads & CRM", icon: Users },
  { to: "/call-studio", label: "AI Call Studio", icon: PhoneCall },
  { to: "/campaigns", label: "Campaigns", icon: Megaphone },
  { to: "/properties", label: "Properties", icon: Building2 },
  { to: "/testing", label: "Testing & Audit", icon: FlaskConical },
];

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
}

export function Sidebar({ mobileOpen, onCloseMobile }: SidebarProps) {
  const { data: health, isError } = useSystemHealth();
  const isConnected = Boolean(health && !isError);
  const modeLabel = health?.live_dial_allowed ? "Live Mode" : "Simulation Mode";

  const content = (
    <div className="flex h-full w-[250px] flex-col bg-[#14243A] text-white">
      {/* Brand header */}
      <div className="flex items-center justify-between border-b border-white/10 px-5 py-5">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#168C83] text-white shadow-sm">
            <Building2 className="h-5 w-5" />
          </div>
          <div>
            <div className="text-[15px] font-bold tracking-wider text-white">
              URBANNEST
            </div>
            <div className="text-[11px] text-slate-300">
              Intelligent Property Operations
            </div>
          </div>
        </div>
        <button
          type="button"
          onClick={onCloseMobile}
          aria-label="Close navigation"
          className="rounded-lg p-1 text-slate-300 hover:bg-white/10 lg:hidden"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      {/* Primary Nav */}
      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        <div className="px-3 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
          Operations
        </div>
        {PRIMARY_NAV.map((item) => {
          const Icon = item.icon;
          return (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              onClick={onCloseMobile}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-3 rounded-lg px-3 py-2.5 text-[14px] font-medium transition-colors",
                  isActive
                    ? "bg-[#168C83]/20 text-white ring-1 ring-[#168C83]/50"
                    : "text-slate-300 hover:bg-white/8 hover:text-white"
                )
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={cn(
                      "h-4 w-4 shrink-0",
                      isActive ? "text-[#2DD4BF]" : "text-slate-400"
                    )}
                  />
                  <span>{item.label}</span>
                </>
              )}
            </NavLink>
          );
        })}
      </nav>

      {/* Bottom section */}
      <div className="border-t border-white/10 px-3 py-3 space-y-2">
        <NavLink
          to="/settings"
          onClick={onCloseMobile}
          className={({ isActive }) =>
            cn(
              "flex items-center gap-3 rounded-lg px-3 py-2.5 text-[14px] font-medium transition-colors",
              isActive
                ? "bg-[#168C83]/20 text-white ring-1 ring-[#168C83]/50"
                : "text-slate-300 hover:bg-white/8 hover:text-white"
            )
          }
        >
          <Settings className="h-4 w-4 text-slate-400" />
          <span>Settings</span>
        </NavLink>

        {/* Backend Status + Mode */}
        <div className="rounded-lg bg-white/5 px-3 py-2.5 text-[12px]">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Backend</span>
            <span className="inline-flex items-center gap-1.5 font-medium text-slate-100">
              <span
                className={cn(
                  "h-2 w-2 rounded-full",
                  isConnected ? "bg-[#16845B]" : "bg-[#C94A4A]"
                )}
              />
              {isConnected ? "Connected" : "Disconnected"}
            </span>
          </div>
          <div className="mt-1 flex items-center justify-between">
            <span className="text-slate-400">Mode</span>
            <span className="font-medium text-teal-300">{isConnected ? modeLabel : "Offline"}</span>
          </div>
        </div>

        {/* Local Demo Profile */}
        <div className="flex items-center gap-2.5 px-2 pt-1">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-[#183B56] text-[12px] font-semibold text-white ring-1 ring-white/20">
            UN
          </div>
          <div className="min-w-0">
            <div className="truncate text-[13px] font-medium text-white">Operations Console</div>
            <div className="truncate text-[11px] text-slate-400">Local Workspace</div>
          </div>
        </div>
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop fixed sidebar */}
      <aside className="hidden lg:block lg:w-[250px] lg:shrink-0">
        <div className="sticky top-0 h-screen">{content}</div>
      </aside>

      {/* Mobile/Tablet drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/50" onClick={onCloseMobile} />
          <div className="relative z-10 h-full">{content}</div>
        </div>
      )}
    </>
  );
}
