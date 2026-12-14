import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ShieldCheck, Play } from "lucide-react";
import type { Lead } from "@/types/lead";

const campaignSchema = z.object({
  campaignName: z.string().trim().min(2, "Enter a campaign name"),
  count: z.coerce.number().int().min(1, "Min 1 lead").max(50, "Max 50 leads"),
});

type CampaignFormValues = z.infer<typeof campaignSchema>;

interface CampaignBuilderProps {
  leads: Lead[];
  isRunning: boolean;
  onRequestRun: (values: CampaignFormValues) => void;
}

export function CampaignBuilder({ leads, isRunning, onRequestRun }: CampaignBuilderProps) {
  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<CampaignFormValues>({
    resolver: zodResolver(campaignSchema),
    defaultValues: {
      campaignName: "",
      count: 5,
    },
  });

  const eligible = leads.filter((l) => l.consent_status === "GRANTED" && l.suppressed === 0 && l.do_not_call === 0);
  const suppressed = leads.filter((l) => l.suppressed === 1 || l.do_not_call === 1);

  const langCounts = eligible.reduce<Record<string, number>>((acc, l) => {
    const lang = l.preferred_language || "Telugu";
    acc[lang] = (acc[lang] || 0) + 1;
    return acc;
  }, {});

  return (
    <form
      onSubmit={handleSubmit(onRequestRun)}
      className="rounded-xl border border-[#E5EAF0] bg-white p-5 shadow-[0_1px_2px_rgba(16,24,40,0.04)] space-y-4"
    >
      <h2 className="text-[17px] font-semibold text-[#182230]">Campaign Configuration</h2>

      <div>
        <label className="block text-[12px] font-medium text-[#64748B]">Campaign Name</label>
        <input
          type="text"
          placeholder="e.g., Kokapet Synthetic Batch"
          {...register("campaignName")}
          className="mt-1 h-9 w-full rounded-[8px] border border-[#E7E5E0] bg-white px-3 text-[13px] text-[#141619] focus:border-[#0F5C4D] focus:outline-none"
        />
        {errors.campaignName && (
          <p className="mt-1 text-[11px] text-[#C94A4A]">{errors.campaignName.message}</p>
        )}
      </div>

      <div>
        <label className="block text-[12px] font-medium text-[#64748B]">
          Number of Eligible Leads to Simulate (1–50)
        </label>
        <input
          type="number"
          min={1}
          max={50}
          {...register("count")}
          className="mt-1 h-9 w-full rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] px-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:bg-white focus:outline-none"
        />
        {errors.count && (
          <p className="mt-1 text-[11px] text-[#C94A4A]">{errors.count.message}</p>
        )}
      </div>

      <div className="rounded-lg border border-[#E5EAF0] bg-[#F7F8FA] p-3.5 text-[12px] space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Consent-Eligible Leads</span>
          <span className="font-semibold text-[#16845B]">{eligible.length}</span>
        </div>
        <div className="flex items-center justify-between">
          <span className="text-[#64748B]">Suppressed / DND (Blocked)</span>
          <span className="font-semibold text-[#C94A4A]">{suppressed.length}</span>
        </div>
        <div className="border-t border-[#E5EAF0] pt-2 text-[#64748B]">
          Languages:{" "}
          <span className="font-medium text-[#182230]">
            {Object.entries(langCounts)
              .map(([k, v]) => `${k} (${v})`)
              .join(" · ") || "None"}
          </span>
        </div>
      </div>

      <div className="flex items-start gap-2 rounded-lg border border-[#A7F3D0] bg-[#ECFDF5] p-3 text-[12px] text-[#16845B]">
        <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          Simulation only: DND, withdrawn consent, and non-synthetic contacts are strictly excluded by backend gates.
        </span>
      </div>

      <button
        type="submit"
        disabled={isRunning || eligible.length === 0}
        className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#183B56] px-4 py-2.5 text-[13px] font-medium text-white hover:bg-[#14243A] disabled:opacity-50"
      >
        <Play className="h-4 w-4" />
        {isRunning ? "Running Simulation..." : "Run Campaign Simulation"}
      </button>
    </form>
  );
}
