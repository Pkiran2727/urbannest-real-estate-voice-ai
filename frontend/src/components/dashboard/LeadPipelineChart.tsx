import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Lead } from "@/types/lead";

const PIPELINE_STAGES = [
  { key: "NEW", label: "New", color: "#183B56" },
  { key: "NOT_ASSESSED", label: "Not Assessed", color: "#94A3B8" },
  { key: "HOT", label: "Hot", color: "#16845B" },
  { key: "WARM", label: "Warm", color: "#D99224" },
  { key: "COLD", label: "Cold", color: "#64748B" },
  { key: "CALLBACK", label: "Callback", color: "#4779B8" },
  { key: "NOT_INTERESTED", label: "Not Interested", color: "#94A3B8" },
  { key: "DO_NOT_CALL", label: "Do Not Call", color: "#C94A4A" },
];

export function LeadPipelineChart({ leads }: { leads: Lead[] }) {
  const data = PIPELINE_STAGES.map((stage) => {
    const count = leads.filter((l) => {
      if (stage.key === "NEW") return (l.lead_status || "").toUpperCase() === "NEW";
      if (stage.key === "DO_NOT_CALL") {
        return l.suppressed === 1 || l.do_not_call === 1 || l.interest_status === "DO_NOT_CALL";
      }
      return (l.interest_status || "").toUpperCase() === stage.key;
    }).length;
    return { name: stage.label, count, color: stage.color };
  });

  return (
    <div className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)]">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h2 className="text-[17px] font-semibold text-[#182230]">Lead Pipeline Distribution</h2>
          <p className="text-[12px] text-[#64748B]">
            Live breakdown across qualification and suppression stages
          </p>
        </div>
      </div>
      <div className="h-[260px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data} margin={{ top: 8, right: 12, left: -16, bottom: 16 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF0" vertical={false} />
            <XAxis
              dataKey="name"
              tick={{ fill: "#64748B", fontSize: 11 }}
              axisLine={{ stroke: "#E5EAF0" }}
              tickLine={false}
              interval={0}
              angle={-15}
              textAnchor="end"
            />
            <YAxis
              tick={{ fill: "#64748B", fontSize: 12 }}
              axisLine={false}
              tickLine={false}
              allowDecimals={false}
            />
            <Tooltip
              cursor={{ fill: "#F7F8FA" }}
              contentStyle={{
                borderRadius: "8px",
                borderColor: "#E5EAF0",
                fontSize: "12px",
              }}
            />
            <Bar dataKey="count" radius={[6, 6, 0, 0]} maxBarSize={42} isAnimationActive={false}>
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
