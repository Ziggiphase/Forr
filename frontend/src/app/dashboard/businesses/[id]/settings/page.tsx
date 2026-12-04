"use client";

import { useParams, useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import BusinessForm from "@/components/app/BusinessForm";
import DeliveryFees from "@/components/app/DeliveryFees";
import Dialog from "@/components/app/Dialog";
import { buttonClass, Card, ErrorState, inputClass, NotFoundState, PageHeader, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import type { Business } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

export default function BusinessSettingsPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [state, reload] = useLoad(useCallback(() => api<Business>(`/businesses/${id}`), [id]));
  const [saved, setSaved] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (state.status === "loading") return <Skeleton className="mx-auto h-96 w-full max-w-3xl" />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;
  const business = state.data;
  const nameMatches = typed.trim() === business.name;

  async function remove() {
    setBusy(true);
    setError("");
    try {
      await api(`/businesses/${business.id}`, { method: "DELETE" });
      router.push("/dashboard");
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <PageHeader title="Business settings" subtitle="Details about this business." />

      <Card className="p-6">
        {saved && (
          <p className="mb-5 rounded-lg bg-sky-tint px-4 py-3 text-sm text-ink" role="status">
            Saved.
          </p>
        )}
        <BusinessForm
          key={business.id}
          existing={business}
          submitLabel="Save changes"
          onCreated={() => {
            setSaved(true);
            // Lets the business switcher in the top bar show the new name (AppFrame listens for this).
            window.dispatchEvent(new Event("forr:businesses-changed"));
          }}
        />
      </Card>

      <DeliveryFees key={`fees-${business.id}`} business={business} />

      <Card className="border-error/40 p-6">
        <h2 className="font-semibold text-error">Delete this business</h2>
        <p className="mt-1 text-sm text-slate">
          Removes {business.name} with its products, conversations, orders and plan. Customers who message it will no longer get answers. This can&apos;t be undone.
        </p>
        <button
          type="button"
          onClick={() => {
            setTyped("");
            setError("");
            setDeleting(true);
          }}
          className="mt-4 rounded-lg border border-error px-4 py-2 text-sm font-semibold text-error hover:bg-error-container"
        >
          Delete business…
        </button>
      </Card>

      <Dialog open={deleting} onClose={() => setDeleting(false)} title="Delete this business?">
        <div className="space-y-4 text-sm">
          <p className="text-ink">
            Type <span className="font-semibold">{business.name}</span> to confirm.
          </p>
          <input value={typed} onChange={(e) => setTyped(e.target.value)} aria-label="Business name to confirm" className={inputClass} autoComplete="off" />
          {error && (
            <p className="rounded-lg bg-error-container px-3 py-2 text-error" role="alert">
              {error}
            </p>
          )}
          <div className="flex justify-end gap-3">
            <button type="button" onClick={() => setDeleting(false)} className={buttonClass.secondary}>
              Keep it
            </button>
            <button type="button" onClick={remove} disabled={!nameMatches || busy} className="rounded-lg bg-error px-4 py-2 font-semibold text-white disabled:opacity-50">
              {busy ? "Deleting…" : "Delete forever"}
            </button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
