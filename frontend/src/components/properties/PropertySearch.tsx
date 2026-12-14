import { Search } from "lucide-react";

export function PropertySearch({
  value,
  onChange,
}: {
  value: string;
  onChange: (val: string) => void;
}) {
  return (
    <div className="relative max-w-md">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#64748B]" />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Filter projects by name, location, or BHK..."
        className="h-9 w-full rounded-lg border border-[#E5EAF0] bg-white pl-9 pr-3 text-[13px] text-[#182230] focus:border-[#183B56] focus:outline-none"
      />
    </div>
  );
}
