import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { PhoneCall, Play, RotateCcw, ShieldAlert } from "lucide-react";
import { isStrictE164, normalizeE164 } from "@/lib/eligibility";
import { maskPhoneNumber } from "@/lib/formatters";

const dialSchema = z.object({
  to_number: z
    .string()
    .transform((val) => normalizeE164(val))
    .refine((val) => isStrictE164(val), {
      message: "Strict E.164 required: + followed by 8–15 digits (1-9 start)",
    }),
  host_url: z
    .string()
    .trim()
    .url("Enter a valid public webhook URL (https://...)"),
});

type DialFormValues = z.infer<typeof dialSchema>;

interface CallControlsProps {
  simEligible: boolean;
  liveEligible: boolean;
  liveStatusLabel: string;
  storedPhone?: string | null;
  authorizedPhone?: string | null;
  onTargetNumberChange?: (val: string) => void;
  simLanguage: string;
  onSimLanguageChange: (lang: string) => void;
  simActive: boolean;
  isStartingSim: boolean;
  isDialingLive: boolean;
  onStartSim: () => void;
  onResetSim: () => void;
  onDialLive: (values: DialFormValues) => void;
}

export function CallControls({
  simEligible,
  liveEligible,
  liveStatusLabel,
  storedPhone,
  authorizedPhone,
  onTargetNumberChange,
  simLanguage,
  onSimLanguageChange,
  simActive,
  isStartingSim,
  isDialingLive,
  onStartSim,
  onResetSim,
  onDialLive,
}: CallControlsProps) {
  const safeAuthorizedPhone =
    liveEligible &&
    authorizedPhone &&
    !authorizedPhone.includes("•") &&
    !authorizedPhone.includes("*")
      ? normalizeE164(authorizedPhone)
      : "";
  const prefillPhone = isStrictE164(safeAuthorizedPhone) ? safeAuthorizedPhone : "";

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors },
  } = useForm<DialFormValues>({
    resolver: zodResolver(dialSchema),
    defaultValues: {
      to_number: prefillPhone,
      host_url: "https://your-ngrok-url.ngrok-free.dev",
    },
  });

  useEffect(() => {
    setValue("to_number", prefillPhone);
  }, [prefillPhone, setValue]);

  const watchedNumber = watch("to_number");
  useEffect(() => {
    onTargetNumberChange?.(watchedNumber || "");
  }, [watchedNumber, onTargetNumberChange]);

  return (
    <div className="space-y-4">
      {/* Browser Simulation Controls */}
      <div className="rounded-xl border border-[#E5EAF0] bg-white p-4 space-y-3">
        <div className="text-[12px] font-semibold uppercase tracking-wide text-[#64748B]">
          Browser Simulation
        </div>
        <div>
          <label className="block text-[11px] font-medium text-[#64748B]">
            Simulator Language
          </label>
          <select
            aria-label="Simulator Language"
            value={simLanguage}
            disabled={simActive}
            onChange={(e) => onSimLanguageChange(e.target.value)}
            className="mt-1 h-8 w-full rounded-lg border border-[#E5EAF0] bg-white px-2.5 text-[12px] text-[#182230] focus:border-[#183B56] focus:outline-none disabled:opacity-55"
          >
            <option value="Telugu">Telugu</option>
            <option value="English">English</option>
            <option value="Hindi">Hindi</option>
          </select>
        </div>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={!simEligible || isStartingSim}
            onClick={onStartSim}
            className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#183B56] px-3 py-2 text-[13px] font-medium text-white hover:bg-[#14243A] disabled:cursor-not-allowed disabled:opacity-45"
          >
            <Play className="h-3.5 w-3.5" />
            {isStartingSim ? "Starting..." : "Start Simulation"}
          </button>
          {simActive && (
            <button
              type="button"
              onClick={onResetSim}
              aria-label="Reset simulation"
              className="inline-flex items-center justify-center rounded-lg border border-[#E5EAF0] bg-white px-3 py-2 text-[13px] font-medium text-[#182230] hover:bg-[#F7F8FA]"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>

      {/* Live Twilio Telephony Controls */}
      <form
        onSubmit={handleSubmit(onDialLive)}
        className="rounded-[12px] border border-[#E7E5E0] bg-white p-4 space-y-3"
      >
        <div className="flex items-center justify-between gap-2">
          <span className="text-[11px] font-semibold uppercase tracking-wide text-[#5B616E]">
            Twilio PSTN Call
          </span>
          <span className={`text-[11px] font-medium ${liveEligible ? "text-[#146C43]" : "text-[#B42318]"}`}>
            {liveEligible ? "Eligible" : "Restricted"}
          </span>
        </div>

        {!liveEligible && (
          <div className="flex items-start gap-2 rounded-[8px] border border-[#F5DEC0] bg-[#FEF7EC] p-2.5 text-[11px] text-[#9A5B13]">
            <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>
              Live PSTN dialing is unavailable ({liveStatusLabel}). Use Browser Simulation above to test conversations safely.
            </span>
          </div>
        )}

        <div>
          <label className="block text-[11px] font-medium text-[#5B616E]">
            Target Phone Number
          </label>
          {liveEligible ? (
            <input
              type="text"
              {...register("to_number")}
              className="mt-1 h-8 w-full rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] px-2.5 text-[12px] text-[#141619] focus:border-[#0F5C4D] focus:bg-white focus:outline-none"
            />
          ) : (
            <input
              type="text"
              value={maskPhoneNumber(storedPhone)}
              readOnly
              disabled
              aria-label="Target Phone Number (Masked)"
              className="mt-1 h-8 w-full rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] px-2.5 text-[12px] text-[#141619] disabled:opacity-60"
            />
          )}
          {errors.to_number && liveEligible && (
            <p className="mt-1 text-[11px] text-[#B42318]">{errors.to_number.message}</p>
          )}
        </div>

        <div>
          <label className="block text-[11px] font-medium text-[#5B616E]">
            Public Webhook URL (ngrok)
          </label>
          <input
            type="text"
            {...register("host_url")}
            disabled={!liveEligible}
            className="mt-1 h-8 w-full rounded-[8px] border border-[#E7E5E0] bg-[#FAF9F6] px-2.5 text-[12px] text-[#141619] focus:border-[#0F5C4D] focus:bg-white focus:outline-none disabled:opacity-60"
          />
          {errors.host_url && liveEligible && (
            <p className="mt-1 text-[11px] text-[#B42318]">{errors.host_url.message}</p>
          )}
        </div>

        <button
          type="submit"
          disabled={!liveEligible || isDialingLive}
          className="inline-flex w-full items-center justify-center gap-2 rounded-[8px] bg-[#0F5C4D] px-3 py-2 text-[12px] font-medium text-white hover:bg-[#0B473B] disabled:cursor-not-allowed disabled:bg-[#E7E5E0] disabled:text-[#5B616E]"
        >
          <PhoneCall className="h-3.5 w-3.5" />
          {isDialingLive ? "Dialing..." : liveEligible ? "Dial Live Phone" : liveStatusLabel}
        </button>
      </form>
    </div>
  );
}
