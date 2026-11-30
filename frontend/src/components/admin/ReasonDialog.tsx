"use client";

import { useState } from "react";
import Dialog from "@/components/app/Dialog";
import { buttonClass, inputClass } from "@/components/app/ui";
import { errorText } from "@/lib/api";

/** Confirm an admin action with a written reason (it goes into the audit log). */
export default function ReasonDialog({
  open,
  title,
  description,
  confirmLabel,
  danger = true,
  onConfirm,
  onClose,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmLabel: string;
  danger?: boolean;
  onConfirm: (reason: string) => Promise<void>;
  onClose: () => void;
}) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function confirm() {
    if (reason.trim().length < 3) return setError("Write a short reason; it's kept in the audit log.");
    setBusy(true);
    setError("");
    try {
      await onConfirm(reason.trim());
      setReason("");
      onClose();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title={title}>
      <div className="space-y-4 text-sm">
        <p className="text-ink">{description}</p>
        <label className="block font-medium text-ink">
          Reason
          <textarea value={reason} onChange={(e) => setReason(e.target.value)} rows={3} maxLength={500} className={inputClass} />
        </label>
        {error && (
          <p className="rounded-lg bg-error-container px-3 py-2 text-error" role="alert">
            {error}
          </p>
        )}
        <div className="flex justify-end gap-3">
          <button type="button" onClick={onClose} className={buttonClass.secondary}>
            Cancel
          </button>
          <button
            type="button"
            onClick={confirm}
            disabled={busy}
            className={danger ? "rounded-lg bg-error px-4 py-2 font-semibold text-white disabled:opacity-60" : buttonClass.primary}
          >
            {busy ? "Saving…" : confirmLabel}
          </button>
        </div>
      </div>
    </Dialog>
  );
}
