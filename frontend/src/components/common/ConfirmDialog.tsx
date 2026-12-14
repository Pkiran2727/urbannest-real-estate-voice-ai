interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  onConfirm,
  onCancel,
}: ConfirmDialogProps) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4">
      <div className="w-full max-w-md rounded-xl border border-[#E5EAF0] bg-white p-6 shadow-xl">
        <h3 className="text-[17px] font-semibold text-[#182230]">{title}</h3>
        <p className="mt-2 text-[14px] leading-relaxed text-[#64748B]">{description}</p>
        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="rounded-lg border border-[#E5EAF0] bg-white px-4 py-2 text-[13px] font-medium text-[#182230] hover:bg-[#F7F8FA]"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            className="rounded-lg bg-[#183B56] px-4 py-2 text-[13px] font-medium text-white hover:bg-[#14243A]"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
