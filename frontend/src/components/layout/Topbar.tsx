import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Bell, LogOut, Menu, Search } from "lucide-react";
import { Breadcrumbs } from "./Breadcrumbs";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useOperatorAuth } from "@/components/auth/OperatorAuthGate";
import { useSystemHealth } from "@/hooks/useSystemHealth";
import { useAuditLogs } from "@/hooks/useScenarios";
import { getCurrentISTClock, formatShortIST } from "@/lib/formatters";

const ROUTE_TITLES: Record<string, string> = {
  "/": "Overview",
  "/leads": "Leads",
  "/call-studio": "Call Studio",
  "/campaigns": "Campaigns",
  "/properties": "Properties",
  "/testing": "Testing & Audit",
  "/settings": "Settings",
};

export function Topbar({ onOpenMobileNav }: { onOpenMobileNav: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { data: health, isError } = useSystemHealth();
  const { data: audit } = useAuditLogs(6);
  const { logout } = useOperatorAuth();

  const [searchTerm, setSearchTerm] = useState("");
  const [clock, setClock] = useState(getCurrentISTClock);
  const [notifOpen, setNotifOpen] = useState(false);

  useEffect(() => {
    const timer = setInterval(() => setClock(getCurrentISTClock()), 30000);
    return () => clearInterval(timer);
  }, []);

  const isLeadDetail = location.pathname.startsWith("/leads/");
  const pageTitle = isLeadDetail
    ? decodeURIComponent(location.pathname.replace("/leads/", ""))
    : ROUTE_TITLES[location.pathname] || "UrbanNest";

  const breadcrumbs = isLeadDetail
    ? [{ label: "UrbanNest", to: "/" }, { label: "Leads", to: "/leads" }, { label: pageTitle }]
    : [{ label: "UrbanNest", to: "/" }, { label: pageTitle }];

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = searchTerm.trim();
    if (!q) return;
    navigate(`/leads?q=${encodeURIComponent(q)}`);
  }

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-[#E7E5E0] bg-white/95 px-4 backdrop-blur-sm sm:px-6 lg:px-8">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMobileNav}
          aria-label="Open navigation"
          className="rounded-[7px] border border-[#E7E5E0] p-1.5 text-[#141619] hover:bg-[#F3F2EE] lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <Breadcrumbs items={breadcrumbs} />
      </div>

      <div className="flex items-center gap-2.5">
        <form onSubmit={handleSearchSubmit} className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[#8A909B]" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search leads by name or ID..."
            aria-label="Search leads"
            className="h-8 w-56 rounded-[7px] border border-[#E7E5E0] bg-[#FAF9F6] pl-8 pr-3 text-[12px] text-[#141619] placeholder:text-[#8A909B] focus:border-[#0F5C4D] focus:bg-white focus:outline-none lg:w-64"
          />
        </form>

        <div className="hidden sm:block">
          <StatusBadge value={health && !isError ? "Connected" : "Disconnected"} />
        </div>

        <span className="hidden xl:inline-block tabular-nums text-[12px] text-[#5B616E]">
          {clock}
        </span>

        <div className="relative">
          <button
            type="button"
            onClick={() => setNotifOpen((prev) => !prev)}
            aria-label="Recent CRM events"
            className="relative rounded-[7px] border border-[#E7E5E0] bg-white p-1.5 text-[#5B616E] hover:bg-[#F3F2EE] hover:text-[#141619]"
          >
            <Bell className="h-4 w-4" />
            {(audit?.events?.length ?? 0) > 0 && (
              <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-[#0F5C4D]" />
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-80 rounded-[10px] border border-[#E7E5E0] bg-white p-3 shadow-lg">
              <div className="mb-2 flex items-center justify-between border-b border-[#E7E5E0] pb-2">
                <span className="text-[12px] font-semibold text-[#141619]">Recent Audit Events</span>
                <button
                  type="button"
                  onClick={() => setNotifOpen(false)}
                  className="text-[11px] text-[#5B616E] hover:text-[#141619]"
                >
                  Close
                </button>
              </div>
              {audit?.events && audit.events.length > 0 ? (
                <ul className="space-y-2 max-h-64 overflow-y-auto">
                  {audit.events.slice(0, 5).map((ev) => (
                    <li key={ev.event_id} className="rounded-[6px] bg-[#FAF9F6] p-2 text-[12px]">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-[#141619] truncate">{ev.event_type}</span>
                        <span className="shrink-0 tabular-nums text-[10px] text-[#8A909B]">
                          {formatShortIST(ev.created_at)}
                        </span>
                      </div>
                      <div className="mt-0.5 truncate text-[11px] text-[#5B616E]">
                        {ev.lead_id} · {ev.details}
                      </div>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="py-4 text-center text-[12px] text-[#5B616E]">No recent events recorded.</p>
              )}
            </div>
          )}
        </div>

        <button
          type="button"
          onClick={() => void logout()}
          aria-label="Sign out"
          title="Sign out of operator session"
          className="inline-flex h-8 items-center gap-1.5 rounded-[7px] border border-[#E7E5E0] bg-white px-2.5 text-[12px] font-medium text-[#5B616E] hover:bg-[#F3F2EE] hover:text-[#141619]"
        >
          <LogOut className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Sign Out</span>
        </button>
      </div>
    </header>
  );
}
