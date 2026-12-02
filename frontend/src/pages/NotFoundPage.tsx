import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";

export function NotFoundPage() {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <div className="text-[48px] font-bold text-[#183B56]">404</div>
      <h1 className="mt-2 text-[22px] font-semibold text-[#182230]">Page Not Found</h1>
      <p className="mt-1 text-[14px] text-[#64748B]">
        The requested operations route does not exist.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex items-center gap-2 rounded-lg bg-[#183B56] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#14243A]"
      >
        <ArrowLeft className="h-4 w-4" /> Return to Overview
      </Link>
    </div>
  );
}
