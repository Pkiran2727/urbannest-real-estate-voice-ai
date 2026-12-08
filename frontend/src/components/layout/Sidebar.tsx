import { NavLink } from "react-router-dom";
import {
  Building2,
  Compass,
  FlaskConical,
  LayoutDashboard,
  Megaphone,
  PanelLeftClose,
  PanelLeftOpen,
  PhoneCall,
  Settings,
  Users,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useSystemHealth } from "@/hooks/useSystemHealth";

const PRIMARY_NAV = [
  { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
  { to: "/leads", label: "Leads", icon: Users },
  { to: "/call-studio", label: "Call Studio", icon: PhoneCall },
  { to: "/campaigns", label: "Campaigns", icon: Megaphone },
  { to: "/properties", label: "Properties", icon: Building2 },
  { to: "/testing", label: "Testing & Audit", icon: FlaskConical },
  { to: "/settings", label: "Settings", icon: Settings },
];

interface SidebarProps {
  mobileOpen: boolean;
  onCloseMobile: () => void;
  collapsed: boolean;
  onToggleCollapse: () => void;
}

export function Sidebar({
  mobileOpen,
  onCloseMobile,
  collapsed,
  onToggleCollapse,
}: SidebarProps) {
  const { data: health, isError } = useSystemHealth();
  const isConnected = Boolean(health && !isError);
  const modeLabel = health?.live_dial_allowed ? "Live Mode" : "Simulation Mode";

  const renderNav = (isMobile = false) => {
    const isCompact = !isMobile && collapsed;
    return (
      <div
        className={cn(
          "flex h-full flex-col bg-[#111917] text-[#E8EAE6] transition-all duration-200",
          isCompact ? "w-[68px]" : "w-[244px]"
        )}
      >
        {/* Brand */}
        <div
          className={cn(
            "flex h-14 items-center border-b border-white/10",
            isCompact ? "justify-center px-2" : "justify-between px-4"
          )}
        >
          <div className="flex items-center gap-2.5 min-w-0">
            <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-[8px] bg-[#0F5C4D] text-white">
              <Building2 className="h-4 w-4" />
            </div>
            {!isCompact && (
              <div className="min-w-0">
                <div className="truncate text-[13px] font-semibold tracking-wide text-white">
                  URBANNEST
                </div>
                <div className="truncate text-[11px] text-[#9BA39F]">
                  Sales & Voice CRM
                </div>
              </div>
            )}
          </div>
          {isMobile ? (
            <button
              type="button"
              onClick={onCloseMobile}
              aria-label="Close navigation"
              className="rounded-md p-1.5 text-[#9BA39F] hover:bg-white/10 hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          ) : (
            !isCompact && (
              <button
                type="button"
                onClick={onToggleCollapse}
                aria-label="Collapse sidebar"
                title="Collapse sidebar"
                className="hidden rounded-md p-1.5 text-[#9BA39F] hover:bg-white/10 hover:text-white lg:inline-flex"
              >
                <PanelLeftClose className="h-4 w-4" />
              </button>
            )
          )}
        </div>

        {isCompact && (
          <div className="flex justify-center border-b border-white/10 py-2">
            <button
              type="button"
              onClick={onToggleCollapse}
              aria-label="Expand sidebar"
              title="Expand sidebar"
              className="rounded-md p-1.5 text-[#9BA39F] hover:bg-white/10 hover:text-white"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          </div>
        )}

        {/* Primary Menu */}
        <nav className="flex-1 space-y-0.5 overflow-y-auto px-2.5 py-3" aria-label="Primary">
          {!isCompact && (
            <div className="px-2.5 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-[#7C8681]">
              Workspace
            </div>
          )}
          {PRIMARY_NAV.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onCloseMobile}
                title={isCompact ? item.label : undefined}
                className={({ isActive }) =>
                  cn(
                    "flex items-center gap-2.5 rounded-[7px] px-2.5 py-2 text-[13px] font-medium transition-colors",
                    isCompact && "justify-center px-0",
                    isActive
                      ? "bg-[#1A332D] text-white ring-1 ring-[#265449]"
                      : "text-[#B6BEB9] hover:bg-white/[0.06] hover:text-white"
                  )
                }
              >
                {({ isActive }) => (
                  <>
                    <Icon
                      className={cn(
                        "h-4 w-4 shrink-0",
                        isActive ? "text-[#4FD1B5]" : "text-[#8C9691]"
                      )}
                    />
                    {!isCompact && <span className="truncate">{item.label}</span>}
                  </>
                )}
              </NavLink>
            );
          })}

          <div className="pt-4">
            {!isCompact && (
              <div className="px-2.5 pb-1.5 text-[10px] font-semibold uppercase tracking-wider text-[#7C8681]">
                Presentation
              </div>
            )}
            <NavLink
              to="/venture"
              onClick={onCloseMobile}
              title={isCompact ? "Development Showcase" : undefined}
              className={({ isActive }) =>
                cn(
                  "flex items-center gap-2.5 rounded-[7px] px-2.5 py-2 text-[13px] font-medium transition-colors",
                  isCompact && "justify-center px-0",
                  isActive
                    ? "bg-[#1A332D] text-white ring-1 ring-[#265449]"
                    : "text-[#B6BEB9] hover:bg-white/[0.06] hover:text-white"
                )
              }
            >
              <Compass className="h-4 w-4 shrink-0 text-[#8C9691]" />
              {!isCompact && <span className="truncate">Development Showcase</span>}
            </NavLink>
          </div>
        </nav>

        {/* System Status Footer */}
        <div className="border-t border-white/10 p-3">
          {isCompact ? (
            <div className="flex justify-center" title={`${isConnected ? "API Connected" : "API Offline"} · ${modeLabel}`}>
              <span
                className={cn(
                  "h-2.5 w-2.5 rounded-full",
                  isConnected ? "bg-[#34D399]" : "bg-[#F87171]"
                )}
              />
            </div>
          ) : (
            <div className="rounded-[8px] bg-white/[0.04] px-3 py-2.5 text-[11px] border border-white/[0.06]">
              <div className="flex items-center justify-between">
                <span className="text-[#9BA39F]">API Status</span>
                <span className="inline-flex items-center gap-1.5 font-medium text-white">
                  <span
                    className={cn(
                      "h-1.5 w-1.5 rounded-full",
                      isConnected ? "bg-[#34D399]" : "bg-[#F87171]"
                    )}
                  />
                  {isConnected ? "Connected" : "Offline"}
                </span>
              </div>
              <div className="mt-1 flex items-center justify-between">
                <span className="text-[#9BA39F]">Dial Mode</span>
                <span className="font-medium text-[#4FD1B5]">{modeLabel}</span>
              </div>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <>
      <aside className="hidden lg:block lg:shrink-0">{renderNav(false)}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/45 backdrop-blur-[1px]"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 h-full">{renderNav(true)}</div>
        </div>
      )}
    </>
  );
}
