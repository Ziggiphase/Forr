"use client";

import { useCallback, useState } from "react";
import { Bike, Pencil, Trash2 } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import { buttonClass, Card, EmptyState, ErrorState, inputClass, LoadingCards, PageHeader } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { type Rider, vehicleLine } from "@/lib/delivery";
import { useLoad } from "@/lib/useLoad";

// Riders and drivers belong to the account: every business can hand orders to them.

type Draft = { name: string; phone: string; vehicle: string; plate_number: string };
const EMPTY: Draft = { name: "", phone: "", vehicle: "", plate_number: "" };

export default function RidersPage() {
  const [state, reload] = useLoad(useCallback(() => api<Rider[]>("/riders"), []));
  const [editing, setEditing] = useState<Rider | "new" | null>(null);
  const [error, setError] = useState("");

  async function remove(r: Rider) {
    if (!window.confirm(`Remove ${r.name}? Orders they already have keep their details.`)) return;
    setError("");
    try {
      await api(`/riders/${r.id}`, { method: "DELETE" });
      reload();
    } catch (err) {
      setError(errorText(err));
    }
  }

  const add = (
    <button type="button" onClick={() => setEditing("new")} className={buttonClass.primary}>
      Add rider
    </button>
  );

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <PageHeader
        title="Delivery riders"
        subtitle="Riders and drivers you hand paid orders to. Customers are sent the rider's name and phone number."
        action={state.status === "ready" && state.data.length > 0 ? add : undefined}
      />
      {error && <p className="rounded-lg bg-coral/10 px-3 py-2 text-sm text-ink">{error}</p>}

      {state.status === "loading" ? (
        <LoadingCards count={2} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <EmptyState
          icon={<Bike className="h-8 w-8" aria-hidden />}
          title="No riders yet"
          text="Add the riders or drivers who deliver for you. Any of your businesses can use them."
          action={add}
        />
      ) : (
        <Card>
          <ul className="divide-y divide-line">
            {state.data.map((r) => (
              <li key={r.id} className="flex items-center gap-3 px-4 py-3">
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-ink">{r.name}</p>
                  <p className="text-sm text-slate">
                    {r.phone}
                    {vehicleLine(r) && ` · ${vehicleLine(r)}`}
                  </p>
                </div>
                <button type="button" onClick={() => setEditing(r)} aria-label={`Edit ${r.name}`} className="rounded-lg p-2 text-slate hover:bg-mist hover:text-ink">
                  <Pencil className="h-4 w-4" />
                </button>
                <button type="button" onClick={() => remove(r)} aria-label={`Remove ${r.name}`} className="rounded-lg p-2 text-slate hover:bg-mist hover:text-ink">
                  <Trash2 className="h-4 w-4" />
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}

      <Dialog open={editing !== null} onClose={() => setEditing(null)} title={editing === "new" ? "Add rider" : "Edit rider"}>
        {editing !== null && (
          <RiderForm
            key={editing === "new" ? "new" : editing.id}
            rider={editing === "new" ? null : editing}
            onSaved={() => {
              setEditing(null);
              reload();
            }}
          />
        )}
      </Dialog>
    </div>
  );
}

function RiderForm({ rider, onSaved }: { rider: Rider | null; onSaved: () => void }) {
  const [draft, setDraft] = useState<Draft>(
    rider ? { name: rider.name, phone: rider.phone, vehicle: rider.vehicle ?? "", plate_number: rider.plate_number ?? "" } : EMPTY,
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key: keyof Draft) => (e: React.ChangeEvent<HTMLInputElement>) => setDraft({ ...draft, [key]: e.target.value });

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.name.trim()) return setError("Give the rider a name.");
    if (draft.phone.replace(/\D/g, "").length < 5) return setError("Enter the rider's phone number.");
    setBusy(true);
    setError("");
    try {
      const json = { ...draft, vehicle: draft.vehicle || null, plate_number: draft.plate_number || null };
      await api(rider ? `/riders/${rider.id}` : "/riders", { method: rider ? "PUT" : "POST", json });
      onSaved();
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="space-y-4 text-sm">
      <label className="block">
        <span className="font-medium text-ink">Name</span>
        <input value={draft.name} onChange={set("name")} className={inputClass} autoComplete="off" />
      </label>
      <label className="block">
        <span className="font-medium text-ink">Phone number</span>
        <input value={draft.phone} onChange={set("phone")} inputMode="tel" className={inputClass} autoComplete="off" />
        <span className="mt-1 block text-xs text-slate">Customers are sent this number so they can reach the rider.</span>
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <label className="block">
          <span className="font-medium text-ink">Vehicle</span> <span className="text-slate">(optional)</span>
          <input value={draft.vehicle} onChange={set("vehicle")} placeholder="Motorbike, red Corolla…" className={inputClass} />
        </label>
        <label className="block">
          <span className="font-medium text-ink">Plate number</span> <span className="text-slate">(optional)</span>
          <input value={draft.plate_number} onChange={set("plate_number")} className={inputClass} />
        </label>
      </div>
      {error && <p className="text-coral">{error}</p>}
      <button type="submit" disabled={busy} className={`${buttonClass.primary} w-full`}>
        {busy ? "Saving…" : rider ? "Save changes" : "Add rider"}
      </button>
    </form>
  );
}
