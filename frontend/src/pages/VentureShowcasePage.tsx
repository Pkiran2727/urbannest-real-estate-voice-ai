import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ArrowDown,
  ArrowRight,
  ArrowUp,
  Building2,
  Calendar,
  Flame,
  LayoutDashboard,
  MapPin,
  Pause,
  PhoneCall,
  PhoneForwarded,
  Play,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";
import { VentureCanvasStage } from "@/components/venture/VentureCanvasStage";
import { StatusBadge } from "@/components/common/StatusBadge";
import { useProjects } from "@/hooks/useProjects";
import { useLeads } from "@/hooks/useLeads";
import { useOutcomes } from "@/hooks/useLiveCalls";
import { useSystemHealth, useSystemStatus } from "@/hooks/useSystemHealth";

interface VentureStageMeta {
  id: string;
  step: string;
  shortLabel: string;
  title: string;
  subtitle: string;
  description: string;
  anchorProgress: number;
  milestones: string[];
}

const VENTURE_STAGES: VentureStageMeta[] = [
  {
    id: "masterplan",
    step: "01",
    shortLabel: "Masterplan",
    title: "Land & Statutory Approvals",
    subtitle: "Site Survey, Soil Testing & HMDA / RERA Registration",
    description:
      "Every UrbanNest development begins with clear title verification, geotechnical soil investigation, contour surveying, and statutory masterplan approvals.",
    anchorProgress: 0.08,
    milestones: ["Clear Title & RERA Filing", "Geotechnical Investigation", "Masterplan Layout"],
  },
  {
    id: "foundation",
    step: "02",
    shortLabel: "Foundation",
    title: "Foundation & Substructure",
    subtitle: "Deep Bored Piling & Reinforced Concrete Raft",
    description:
      "Substructure engineering anchors bored cast-in-situ piles into hard strata, followed by high-grade RCC raft slabs and seismic-compliant reinforcement.",
    anchorProgress: 0.29,
    milestones: ["Hard-Strata Piling", "RCC Raft Substructure", "Seismic Reinforcement"],
  },
  {
    id: "superstructure",
    step: "03",
    shortLabel: "Superstructure",
    title: "Superstructure & Facade",
    subtitle: "Tower Elevation, Shear Walls & Glazing Works",
    description:
      "Monolithic formwork drives floor-by-floor structural precision, paired with double-glazed facade systems, MEP risers, and acoustic insulation.",
    anchorProgress: 0.55,
    milestones: ["Shear-Wall Framework", "MEP & Vertical Risers", "Facade Glazing"],
  },
  {
    id: "amenities",
    step: "04",
    shortLabel: "Amenities",
    title: "Clubhouse & Landscape",
    subtitle: "Podium Deck, Recreation & Open Courtyard Greens",
    description:
      "The podium level integrates resident clubhouse facilities, landscaped walkways, swimming deck, rainwater harvesting, and EV-ready parking bays.",
    anchorProgress: 0.77,
    milestones: ["Resident Clubhouse", "Landscaped Podium", "EV & Utility Infrastructure"],
  },
  {
    id: "handover",
    step: "05",
    shortLabel: "Handover",
    title: "Completion & Handover",
    subtitle: "Occupancy Certification & Possession Readiness",
    description:
      "Final commissioning, fire and structural safety sign-offs, and Occupancy Certificate readiness transition each project into active sales and handover.",
    anchorProgress: 0.96,
    milestones: ["Quality Commissioning", "Occupancy Readiness", "Client Handover"],
  },
];

function getStageIndex(progress: number): number {
  if (progress < 0.2) return 0;
  if (progress < 0.42) return 1;
  if (progress < 0.68) return 2;
  if (progress < 0.88) return 3;
  return 4;
}

export function VentureShowcasePage() {
  const navigate = useNavigate();
  const trackRef = useRef<HTMLDivElement | null>(null);
  const portfolioRef = useRef<HTMLElement | null>(null);

  const [progress, setProgress] = useState(0);
  const [isAutoPlaying, setIsAutoPlaying] = useState(false);
  const [mouseOffset, setMouseOffset] = useState({ x: 0, y: 0 });

  const { data: projects = [], isLoading: projectsLoading } = useProjects();
  const { data: leads = [] } = useLeads();
  const { data: outcomes = [] } = useOutcomes(20);
  const { data: health } = useSystemHealth();
  const { data: sysStatus } = useSystemStatus();

  const activeStageIndex = useMemo(() => getStageIndex(progress), [progress]);
  const activeStage = VENTURE_STAGES[activeStageIndex];

  useEffect(() => {
    const onScroll = () => {
      const el = trackRef.current;
      if (!el) return;
      const rect = el.getBoundingClientRect();
      const totalScrollable = el.offsetHeight - window.innerHeight;
      if (totalScrollable <= 0) {
        setProgress(1);
        return;
      }
      const scrolled = Math.max(0, -rect.top);
      setProgress(Math.min(1, scrolled / totalScrollable));
    };

    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    return () => {
      window.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
    };
  }, []);

  useEffect(() => {
    if (!isAutoPlaying) return;
    let rafId = 0;
    let lastTs = performance.now();

    const step = (now: number) => {
      const dt = (now - lastTs) / 1000;
      lastTs = now;
      const el = trackRef.current;
      if (!el) return;
      const totalScrollable = el.offsetHeight - window.innerHeight;
      const maxScrollY = el.offsetTop + totalScrollable;

      if (window.scrollY >= maxScrollY - 2) {
        setIsAutoPlaying(false);
        portfolioRef.current?.scrollIntoView({ behavior: "smooth" });
        return;
      }

      const pxPerSec = totalScrollable / 16;
      window.scrollBy({ top: pxPerSec * dt, behavior: "instant" as ScrollBehavior });
      rafId = requestAnimationFrame(step);
    };

    rafId = requestAnimationFrame(step);
    return () => cancelAnimationFrame(rafId);
  }, [isAutoPlaying]);

  const scrollToProgress = (targetProgress: number) => {
    setIsAutoPlaying(false);
    const el = trackRef.current;
    if (!el) return;
    const totalScrollable = el.offsetHeight - window.innerHeight;
    const targetY = el.offsetTop + totalScrollable * targetProgress;
    window.scrollTo({ top: targetY, behavior: "smooth" });
  };

  const scrollToPortfolio = () => {
    setIsAutoPlaying(false);
    portfolioRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const totalLeads = leads.length;
  const eligibleLeads = leads.filter((l) => l.consent_status === "GRANTED" && l.suppressed === 0).length;
  const hotLeads = leads.filter((l) => l.interest_status === "HOT").length;
  const warmLeads = leads.filter((l) => l.interest_status === "WARM").length;
  const callbackLeads = leads.filter(
    (l) => l.interest_status === "CALLBACK" || l.lead_status === "CALLBACK"
  ).length;
  const completedCalls = outcomes.length;
  const modeBadge = health?.live_dial_allowed ? "Live Mode" : "Simulation Mode";

  return (
    <div
      className="min-h-screen bg-[#10161F] text-white"
      onMouseMove={(e) => {
        const nx = (e.clientX / window.innerWidth - 0.5) * 2;
        const ny = (e.clientY / window.innerHeight - 0.5) * 2;
        setMouseOffset({ x: nx, y: ny });
      }}
    >
      {/* Top Bar */}
      <header className="fixed inset-x-0 top-0 z-50 border-b border-white/10 bg-[#10161F]/85 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-[#183B56] text-[#C5A46D] ring-1 ring-[#C5A46D]/40">
              <Building2 className="h-4 w-4" />
            </div>
            <div>
              <div className="text-[13px] font-semibold tracking-wider text-white">
                URBANNEST PROPERTIES
              </div>
              <div className="text-[11px] text-slate-400">
                Development Lifecycle · Stage {activeStage.step} ({Math.round(progress * 100)}%)
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                if (!isAutoPlaying && progress >= 0.98) {
                  window.scrollTo({ top: 0, behavior: "instant" as ScrollBehavior });
                }
                setIsAutoPlaying((v) => !v);
              }}
              className="inline-flex items-center gap-1.5 rounded-md bg-[#C5A46D] px-3 py-1.5 text-[12px] font-semibold text-[#10161F] hover:bg-[#D4B682]"
            >
              {isAutoPlaying ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {isAutoPlaying ? "Pause" : "Play Walkthrough"}
            </button>
            <button
              type="button"
              onClick={scrollToPortfolio}
              className="hidden sm:inline-flex items-center gap-1.5 rounded-md border border-white/15 bg-white/5 px-3 py-1.5 text-[12px] font-medium text-slate-200 hover:bg-white/10"
            >
              <ArrowDown className="h-3.5 w-3.5" />
              View Portfolio
            </button>
            <Link
              to="/"
              className="inline-flex items-center gap-1.5 rounded-md border border-white/15 bg-white/5 px-3 py-1.5 text-[12px] font-medium text-slate-200 hover:bg-white/10"
            >
              <LayoutDashboard className="h-3.5 w-3.5" />
              Operations Console
            </Link>
          </div>
        </div>
      </header>

      {/* Scroll-Scrubbed Architectural Elevation Track */}
      <div ref={trackRef} className="relative h-[460vh]">
        <div className="sticky top-0 h-screen w-full overflow-hidden">
          <VentureCanvasStage progress={progress} mouseOffset={mouseOffset} />

          <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-[#10161F]/75 via-[#10161F]/15 to-transparent" />
          <div className="pointer-events-none absolute inset-x-0 bottom-0 h-32 bg-gradient-to-t from-[#10161F] to-transparent" />

          {/* Stage Editorial Card */}
          <div className="absolute inset-x-4 top-20 z-20 max-w-md sm:left-8 sm:top-24">
            <div className="rounded-xl border border-white/12 bg-[#141C27]/88 p-6 shadow-xl backdrop-blur-md">
              <div className="flex items-center justify-between border-b border-white/10 pb-3">
                <span className="text-[11px] font-semibold uppercase tracking-[0.16em] text-[#C5A46D]">
                  Phase {activeStage.step} / 05
                </span>
                <span className="font-mono text-[12px] text-slate-300">
                  {Math.round(progress * 100)}%
                </span>
              </div>

              <h1 className="mt-4 text-2xl font-semibold tracking-tight text-white">
                {activeStage.title}
              </h1>
              <p className="mt-1 text-[13px] font-medium text-slate-300">{activeStage.subtitle}</p>
              <p className="mt-3 text-[13px] leading-relaxed text-slate-300/90">
                {activeStage.description}
              </p>

              <div className="mt-4 flex flex-wrap gap-1.5">
                {activeStage.milestones.map((item) => (
                  <span
                    key={item}
                    className="rounded border border-white/10 bg-white/5 px-2.5 py-1 text-[11px] font-medium text-slate-200"
                  >
                    {item}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Bottom Timeline Navigation */}
          <div className="absolute inset-x-0 bottom-5 z-20 mx-auto max-w-5xl px-4">
            <div className="rounded-xl border border-white/12 bg-[#141C27]/90 p-3 backdrop-blur-md">
              <div className="mb-2.5 h-1 w-full overflow-hidden rounded-full bg-white/10">
                <div
                  className="h-full bg-[#C5A46D] transition-all duration-75"
                  style={{ width: `${Math.max(2, Math.round(progress * 100))}%` }}
                />
              </div>
              <div className="grid grid-cols-5 gap-1.5">
                {VENTURE_STAGES.map((st, idx) => {
                  const isCurrent = idx === activeStageIndex;
                  const isDone = idx < activeStageIndex;
                  return (
                    <button
                      key={st.id}
                      type="button"
                      onClick={() => scrollToProgress(st.anchorProgress)}
                      className={`rounded-md px-2.5 py-2 text-left transition-colors ${
                        isCurrent
                          ? "bg-[#C5A46D] text-[#10161F]"
                          : isDone
                          ? "bg-white/10 text-white hover:bg-white/15"
                          : "bg-white/5 text-slate-400 hover:bg-white/10 hover:text-slate-200"
                      }`}
                    >
                      <div className="text-[10px] font-semibold tracking-wider opacity-80">
                        {st.step}
                      </div>
                      <div className="truncate text-[11px] font-semibold sm:text-[12px]">
                        {st.shortLabel}
                      </div>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* FINAL STOP: Active Portfolio & Live Operations */}
      <section
        id="final-points-stop"
        ref={portfolioRef}
        className="relative z-10 scroll-mt-16 border-t border-[#E5EAF0] bg-[#FAF8F5] px-4 py-14 text-[#182230] sm:px-8"
      >
        <div className="mx-auto max-w-7xl space-y-10">
          {/* Header */}
          <div className="flex flex-col justify-between gap-4 border-b border-[#E5EAF0] pb-6 md:flex-row md:items-end">
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#9A7B4F]">
                UrbanNest Properties · Hyderabad
              </div>
              <h2 className="mt-1.5 text-2xl font-bold tracking-tight text-[#14243A] sm:text-3xl">
                Active Portfolio & Operations Summary
              </h2>
              <p className="mt-1 text-[14px] text-[#64748B]">
                Verified project inventory, pricing, and live client pipeline from SQLite & FastAPI.
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2.5">
              <StatusBadge value={health ? modeBadge : "Disconnected"} />
              <button
                type="button"
                onClick={() => scrollToProgress(0)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#E5EAF0] bg-white px-3 py-2 text-[12px] font-medium text-[#182230] hover:bg-slate-50"
              >
                <ArrowUp className="h-3.5 w-3.5" />
                Back to Top
              </button>
              <Link
                to="/call-studio"
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#14243A] px-4 py-2 text-[13px] font-semibold text-white hover:bg-[#1E3B56]"
              >
                <PhoneCall className="h-4 w-4" />
                AI Call Studio
              </Link>
            </div>
          </div>

          {/* Live CRM & Call KPIs */}
          <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
            {[
              { label: "Total Leads", value: totalLeads, icon: Users, color: "text-[#14243A]" },
              { label: "Consent-Eligible", value: eligibleLeads, icon: ShieldCheck, color: "text-[#168C83]" },
              { label: "Hot Leads", value: hotLeads, icon: Flame, color: "text-[#16845B]" },
              { label: "Warm Leads", value: warmLeads, icon: Sparkles, color: "text-[#B45309]" },
              { label: "Callbacks", value: callbackLeads, icon: PhoneForwarded, color: "text-[#4779B8]" },
              { label: "Call Outcomes", value: completedCalls, icon: PhoneCall, color: "text-[#183B56]" },
            ].map((kpi) => {
              const Icon = kpi.icon;
              return (
                <div
                  key={kpi.label}
                  className="rounded-xl border border-[#E5EAF0] bg-white p-4 shadow-[0_1px_2px_rgba(16,24,40,0.04)]"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-medium text-[#64748B]">{kpi.label}</span>
                    <Icon className={`h-4 w-4 ${kpi.color}`} />
                  </div>
                  <div className="mt-2 text-2xl font-bold text-[#182230]">{kpi.value}</div>
                </div>
              );
            })}
          </div>

          {/* Verified Projects */}
          <div>
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-bold text-[#14243A]">
                  Registered Projects ({projects.length})
                </h3>
                <p className="text-[12px] text-[#64748B]">
                  Select any project to review unit availability and brochures
                </p>
              </div>
              <Link
                to="/properties"
                className="inline-flex items-center gap-1 text-[13px] font-semibold text-[#183B56] hover:underline"
              >
                Full Inventory
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            {projectsLoading ? (
              <div className="rounded-xl border border-[#E5EAF0] bg-white p-8 text-center text-[13px] text-[#64748B]">
                Loading project portfolio...
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
                {projects.map((p) => (
                  <button
                    key={p.project_id}
                    type="button"
                    onClick={() => navigate("/properties")}
                    className="group flex flex-col justify-between rounded-xl border border-[#E5EAF0] bg-white p-5 text-left shadow-[0_1px_2px_rgba(16,24,40,0.04)] transition-all hover:border-[#9A7B4F] hover:shadow-md"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded bg-[#14243A]/8 px-2 py-0.5 text-[11px] font-semibold text-[#14243A]">
                          {p.property_type}
                        </span>
                        <StatusBadge value={p.status.replace(/_/g, " ")} />
                      </div>
                      <h4 className="mt-3 text-[17px] font-bold text-[#14243A] group-hover:text-[#9A7B4F]">
                        {p.project_name}
                      </h4>
                      <div className="mt-1 flex items-center gap-1 text-[12px] text-[#64748B]">
                        <MapPin className="h-3.5 w-3.5 text-[#9A7B4F]" />
                        {p.location}, {p.city}
                      </div>
                      <div className="mt-2 text-[12px] text-[#182230]">
                        Configurations: <span className="font-semibold">{p.configurations}</span>
                      </div>
                      <p className="mt-2 line-clamp-2 text-[12px] text-[#64748B]">
                        {p.description}
                      </p>
                    </div>
                    <div className="mt-4 flex items-center justify-between border-t border-[#E5EAF0] pt-3">
                      <div>
                        <div className="text-[10px] uppercase tracking-wide text-[#64748B]">
                          Starting Price
                        </div>
                        <div className="text-[16px] font-bold text-[#183B56]">
                          ₹{p.base_price_lakh} Lakhs
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="text-[10px] uppercase tracking-wide text-[#64748B]">
                          Possession
                        </div>
                        <div className="inline-flex items-center gap-1 text-[12px] font-medium text-[#182230]">
                          <Calendar className="h-3.5 w-3.5 text-[#64748B]" />
                          {p.possession}
                        </div>
                      </div>
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Infrastructure & Quick Navigation */}
          <div className="grid grid-cols-1 gap-4 rounded-xl border border-[#E5EAF0] bg-white p-6 md:grid-cols-2">
            <div>
              <h3 className="text-[15px] font-bold text-[#14243A]">
                System & Voice Infrastructure
              </h3>
              <div className="mt-3 flex flex-wrap gap-2 text-[12px]">
                <span className="rounded-md border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
                  Database: <strong>{sysStatus?.database.status || "Checking..."}</strong>
                </span>
                <span className="rounded-md border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
                  LLM: <strong>{sysStatus?.ollama.configured_model || "Ollama"}</strong>
                </span>
                <span className="rounded-md border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
                  Simulator TTS: <strong>{sysStatus?.simulator_tts?.provider || "gTTS"}</strong>
                </span>
                <span className="rounded-md border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
                  Telephony TTS: <strong>{sysStatus?.telephony_tts?.provider || "Sarvam Bulbul v3"}</strong>
                </span>
                <span className="rounded-md border border-[#E5EAF0] bg-[#F7F8FA] px-3 py-1.5">
                  Knowledge Base:{" "}
                  <strong>{sysStatus?.knowledge_base.points_count ?? 0} brochure vectors</strong>
                </span>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-start gap-2.5 md:justify-end">
              <Link
                to="/"
                className="rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-4 py-2.5 text-[13px] font-semibold text-[#182230] hover:bg-slate-100"
              >
                Operations Overview
              </Link>
              <Link
                to="/leads"
                className="rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-4 py-2.5 text-[13px] font-semibold text-[#182230] hover:bg-slate-100"
              >
                Leads & CRM
              </Link>
              <Link
                to="/call-studio"
                className="rounded-lg bg-[#14243A] px-4 py-2.5 text-[13px] font-semibold text-white hover:bg-[#1E3B56]"
              >
                AI Call Studio
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
