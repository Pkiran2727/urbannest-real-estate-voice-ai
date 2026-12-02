export function LoadingState({ label = "Loading data..." }: { label?: string }) {
  return (
    <div className="space-y-3 rounded-xl border border-[#E5EAF0] bg-white p-6">
      <div className="flex items-center gap-3">
        <div className="h-4 w-4 animate-spin rounded-full border-2 border-[#183B56] border-t-transparent" />
        <span className="text-[13px] font-medium text-[#64748B]">{label}</span>
      </div>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="h-16 animate-pulse rounded-lg bg-[#F1F5F9]" />
        <div className="h-16 animate-pulse rounded-lg bg-[#F1F5F9]" />
        <div className="h-16 animate-pulse rounded-lg bg-[#F1F5F9]" />
      </div>
    </div>
  );
}
