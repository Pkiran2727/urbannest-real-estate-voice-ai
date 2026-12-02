import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import { Bell, Menu, Search, UserCircle2 } from "lucide-react";
import { Breadcrumbs } from "./Breadcrumbs";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useSystemHealth } from "@/hooks/useSystemHealth";
import { useAuditLogs } from "@/hooks/useScenarios";
import { getCurrentISTClock, formatShortIST } from "@/lib/formatters";

const ROUTE_TITLES: Record<string, string> = {
  "/": "Overview",
  "/leads": "Leads & CRM",
  "/call-studio": "AI Call Studio",
  "/campaigns": "Campaigns",
  "/properties": "Properties & KB",
  "/testing": "Testing & Audit",
  "/settings": "Settings",
};

export function Topbar({ onOpenMobileNav }: { onOpenMobileNav: () => void }) {
  const location = useLocation();
  const navigate = useNavigate();
  const { data: health, isError } = useSystemHealth();
  const { data: audit } = useAuditLogs(6);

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
    ? [{ label: "UrbanNest", to: "/" }, { label: "Leads & CRM", to: "/leads" }, { label: pageTitle }]
    : [{ label: "UrbanNest", to: "/" }, { label: pageTitle }];

  function handleSearchSubmit(e: React.FormEvent) {
    e.preventDefault();
    const q = searchTerm.trim();
    if (!q) return;
    navigate(`/leads?q=${encodeURIComponent(q)}`);
  }

  return (
    <header className="sticky top-0 z-30 flex h-[68px] items-center justify-between border-b border-[#E5EAF0] bg-white px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileNav}
          aria-label="Open navigation"
          className="rounded-lg border border-[#E5EAF0] p-2 text-[#182230] hover:bg-[#F7F8FA] lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>
        <Breadcrumbs items={breadcrumbs} />
      </div>

      <div className="flex items-center gap-3">
        {/* Global lead search */}
        <form onSubmit={handleSearchSubmit} className="relative hidden md:block">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
          <input
            type="text"
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            placeholder="Search lead name or ID..."
            className="h-9 w-56 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] pl-9 pr-3 text-[13px] text-[#182230] placeholder:text-[#94A3B8] focus:border-[#183B56] focus:bg-white focus:outline-none lg:w-64"
          />
        </form>

        {/* Backend health */}
        <div className="hidden sm:block">
          <StatusBadge value={health && !isError ? "Connected" : "Disconnected"} />
        </div>

        {/* IST Clock */}
        <span className="hidden xl:inline-block text-[12px] font-medium text-[#64748B]">
          {clock}
        </span>

        {/* Notifications (real recorded events) */}
        <div className="relative">
          <button
            type="button"
            onClick={() => setNotifOpen((prev) => !prev)}
            aria-label="Recent notifications"
            className="relative rounded-lg border border-[#E5EAF0] bg-white p-2 text-[#64748B] hover:bg-[#F7F8FA] hover:text-[#182230]"
          >
            <Bell className="h-4 w-4" />
            {(audit?.events?.length ?? 0) > 0 && (
              <span className="absolute right-1.5 top-1.5 h-1.5 w-1.5 rounded-full bg-[#168C83]" />
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 mt-2 w-80 rounded-xl border border-[#E5EAF0] bg-white p-3 shadow-lg">
              <div className="mb-2 flex items-center justify-between border-b border-[#E5EAF0] pb-2">
                <span className="text-[13px] font-semibold text-[#182230]">Recent System Events</span>
                <button
                  type="button"
                  onClick={() => setNotifOpen(false)}
                  className="text-[11px] text-[#64748B] hover:text-[#182230]"
                >
                  Close
                </button>
              </div>
              <div className="max-h-64 space-y-2 overflow-y-auto">
                {audit?.events?.length ? (
                  audit.events.map((ev) => (
                    <div key={ev.event_id} className="rounded-lg bg-[#F7F8FA] p-2.5 text-[12px]">
                      <div className="flex items-center justify-between font-medium text-[#182230]">
                        <span>{ev.event_type}</span>
                        <span className="text-[11px] text-[#64748B]">{formatShortIST(ev.created_at)}</span>
                      </div>
                      <div className="mt-0.5 text-[#64748B]">{ev.lead_id} — {ev.details}</div>
                    </div>
                  ))
                ) : (
                  <p className="py-4 text-center text-[12px] text-[#64748B]">No recent events recorded.</p>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Profile pill */}
        <div className="hidden sm:flex items-center gap-2 rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-2.5 py-1.5 text-[12px] font-medium text-[#182230]">
          <UserCircle2 className="h-4 w-4 text-[#183B56]" />
          <span>Demo Operator</span>
        </div>
      </div>
    </header>
  );
}
