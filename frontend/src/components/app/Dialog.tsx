"use client";

import { useEffect, useRef } from "react";
import { X } from "lucide-react";

/** A modal panel using the native <dialog> element (focus trap and Esc for free). */
export default function Dialog({
  open,
  onClose,
  title,
  children,
  side = false,
  wide = false,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: React.ReactNode;
  side?: boolean;
  wide?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (open && !el.open) el.showModal();
    if (!open && el.open) el.close();
  }, [open]);

  const placement = side
    ? "ml-auto mr-0 h-full max-h-full w-full max-w-md rounded-none"
    : `w-[calc(100%-2rem)] ${wide ? "max-w-4xl" : "max-w-lg"} rounded-2xl`;

  return (
    <dialog
      ref={ref}
      onClose={onClose}
      onCancel={onClose}
      className={`m-auto bg-white p-0 text-ink shadow-2xl backdrop:bg-ink/40 ${placement}`}
      aria-label={title}
    >
      {open && (
        <div className={`flex h-full flex-col ${side ? "" : "max-h-[90vh]"}`}>
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <h2 className="text-lg font-semibold">{title}</h2>
            <button type="button" onClick={onClose} className="rounded-lg p-1 text-slate hover:bg-mist" aria-label="Close">
              <X className="h-5 w-5" />
            </button>
          </div>
          <div className="flex-1 overflow-y-auto px-5 py-5">{children}</div>
        </div>
      )}
    </dialog>
  );
}
