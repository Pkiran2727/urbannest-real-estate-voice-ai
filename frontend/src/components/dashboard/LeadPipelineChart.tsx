import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Lead } from "@/types/lead";
import { Panel, PanelHeader } from "@/components/ui/primitives";

const BUCKET_COLORS: Record<string, string> = {
  New: "#141619",
  "Not Assessed": "#8A909B",
  Hot: "#0F5C4D",
  Warm: "#B45309",
  Cold: "#475569",
  Callback: "#1D4ED8",
  "Not Interested": "#6B7280",
  "Do Not Call": "#B42318",
};

export function LeadPipelineChart({ leads }: { leads: Lead[] }) {
  const counts = [
    { name: "New", value: leads.filter((l) => (l.lead_status || "NEW") === "NEW").length },
    { name: "Not Assessed", value: leads.filter((l) => (l.interest_status || "NOT_ASSESSED") === "NOT_ASSESSED").length },
    { name: "Hot", value: leads.filter((l) => l.interest_status === "HOT").length },
    { name: "Warm", value: leads.filter((l) => l.interest_status === "WARM").length },
    { name: "Cold", value: leads.filter((l) => l.interest_status === "COLD").length },
    { name: "Callback", value: leads.filter((l) => l.interest_status === "CALLBACK" || l.lead_status === "CALLBACK").length },
    { name: "Not Interested", value: leads.filter((l) => l.interest_status === "NOT_INTERESTED").length },
    { name: "Do Not Call", value: leads.filter((l) => l.suppressed === 1 || l.do_not_call === 1 || l.interest_status === "DO_NOT_CALL").length },
  ];

  const maxVal = Math.max(1, ...counts.map((c) => c.value));

  return (
    <Panel className="h-full">
      <PanelHeader
        title="Lead Pipeline Distribution"
        subtitle="Live breakdown across qualification and DND suppression stages"
      />
      <div className="p-5">
        {/* Desktop & Tablet Chart */}
        <div className="hidden md:block h-[250px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={counts} margin={{ top: 8, right: 8, left: -16, bottom: 16 }}>
              <XAxis
                dataKey="name"
                tick={{ fill: "#5B616E", fontSize: 11 }}
                axisLine={{ stroke: "#E7E5E0" }}
                tickLine={false}
                interval={0}
                angle={-15}
                textAnchor="end"
                height={44}
              />
              <YAxis
                tick={{ fill: "#5B616E", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                allowDecimals={false}
              />
              <Tooltip
                cursor={{ fill: "#F3F2EE" }}
                contentStyle={{
                  borderRadius: 8,
                  border: "1px solid #E7E5E0",
                  fontSize: 12,
                  boxShadow: "0 2px 6px rgba(15,23,42,0.06)",
                }}
              />
              <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={38}>
                {counts.map((entry) => (
                  <Cell key={entry.name} fill={BUCKET_COLORS[entry.name] || "#0F5C4D"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>

        {/* Mobile Compact Horizontal Breakdown (no label collision) */}
        <div className="space-y-2.5 md:hidden">
          {counts.map((entry) => {
            const pct = Math.round((entry.value / maxVal) * 100);
            const color = BUCKET_COLORS[entry.name] || "#0F5C4D";
            return (
              <div key={entry.name} className="space-y-1">
                <div className="flex items-center justify-between text-[12px]">
                  <span className="font-medium text-[#141619]">{entry.name}</span>
                  <span className="font-semibold text-[#141619] tabular-nums">{entry.value}</span>
                </div>
                <div className="h-2 w-full overflow-hidden rounded-full bg-[#F3F2EE]">
                  <div
                    className="h-full rounded-full"
                    style={{ width: `${entry.value > 0 ? Math.max(4, pct) : 0}%`, backgroundColor: color }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </Panel>
  );
}
