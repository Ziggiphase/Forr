"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Bike, Check, Copy, ImagePlus, Pencil, Send, Trash2 } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import { Badge, buttonClass, Card, EmptyState, ErrorState, inputClass, LoadingCards, PageHeader } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { type Rider, riderPhotoUrl, riderStatus, vehicleLine } from "@/lib/delivery";
import { useLoad } from "@/lib/useLoad";

// Riders and drivers belong to the account: every business can hand orders to them.
// Customers get a link to the rider card (photo, name, phone, vehicle) instead of the photo in the chat.

const MAX_PHOTO_MB = 10;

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
        subtitle="Riders and drivers you hand paid orders to. Customers get the rider's name and a link to their rider card, with photo, phone number and vehicle."
        action={state.status === "ready" && state.data.length > 0 ? add : undefined}
      />
      {error && <p className="rounded-lg bg-coral/10 px-3 py-2 text-sm text-ink">{error}</p>}

      <DispatchSetting />
      <InviteCard />

      {state.status === "loading" ? (
        <LoadingCards count={2} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <EmptyState
          icon={<Bike className="h-8 w-8" aria-hidden />}
          title="No riders yet"
          text="Share your invite link with the riders who deliver for you, or add them yourself. Any of your businesses can use them."
          action={add}
        />
      ) : (
        <Card>
          <ul className="divide-y divide-line">
            {state.data.map((r) => (
              <li key={r.id} className="flex items-center gap-3 px-4 py-3">
                <Avatar rider={r} />
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap items-center gap-2 font-medium text-ink">
                    {r.name} <Badge tone={riderStatus(r).tone}>{riderStatus(r).label}</Badge>
                  </p>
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
            onChanged={reload}
          />
        )}
      </Dialog>
    </div>
  );
}

function Avatar({ rider }: { rider: Rider }) {
  const src = riderPhotoUrl(rider);
  return src ? (
    // eslint-disable-next-line @next/next/no-img-element -- served by the backend, already resized
    <img src={src} alt="" className="h-10 w-10 shrink-0 rounded-full border border-line object-cover" />
  ) : (
    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-mist text-slate" aria-hidden>
      <Bike className="h-5 w-5" />
    </span>
  );
}

function RiderForm({ rider, onSaved, onChanged }: { rider: Rider | null; onSaved: () => void; onChanged: () => void }) {
  const [draft, setDraft] = useState<Draft>(
    rider ? { name: rider.name, phone: rider.phone, vehicle: rider.vehicle ?? "", plate_number: rider.plate_number ?? "" } : EMPTY,
  );
  // Once a new rider is added it is edited from then on, so a failed photo upload can be retried without a duplicate.
  const [saved, setSaved] = useState<Rider | null>(rider);
  const [photo, setPhoto] = useState<File | null>(null);
  const [removePhoto, setRemovePhoto] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const set = (key: keyof Draft) => (e: React.ChangeEvent<HTMLInputElement>) => setDraft({ ...draft, [key]: e.target.value });

  const preview = useMemo(() => (photo ? URL.createObjectURL(photo) : null), [photo]);
  useEffect(() => () => void (preview && URL.revokeObjectURL(preview)), [preview]);
  const shownPhoto = preview ?? (saved && !removePhoto ? riderPhotoUrl(saved) : null);

  function pick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) return setError("Choose a photo (JPG, PNG or WebP).");
    if (file.size > MAX_PHOTO_MB * 1024 * 1024) return setError(`That photo is over ${MAX_PHOTO_MB} MB. Choose a smaller one.`);
    setError("");
    setPhoto(file);
    setRemovePhoto(false);
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!draft.name.trim()) return setError("Give the rider a name.");
    if (draft.phone.replace(/\D/g, "").length < 5) return setError("Enter the rider's phone number.");
    setBusy(true);
    setError("");
    try {
      const json = { ...draft, vehicle: draft.vehicle || null, plate_number: draft.plate_number || null };
      const result = await api<Rider>(saved ? `/riders/${saved.id}` : "/riders", { method: saved ? "PUT" : "POST", json });
      if (!saved) onChanged(); // the list shows the new rider even if the photo upload below fails
      setSaved(result);
      if (photo) {
        const form = new FormData();
        form.append("file", photo);
        await api(`/riders/${result.id}/photo`, { method: "PUT", body: form });
      } else if (removePhoto && result.photo_id) {
        await api(`/riders/${result.id}/photo`, { method: "DELETE" });
      }
      onSaved();
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="space-y-4 text-sm">
      <div>
        <p className="font-medium text-ink">
          Photo <span className="font-normal text-slate">(optional)</span>
        </p>
        <div className="mt-1 flex items-center gap-4">
          {shownPhoto ? (
            // eslint-disable-next-line @next/next/no-img-element -- served by the backend, already resized
            <img src={shownPhoto} alt="" className="h-20 w-20 rounded-full border border-line object-cover" />
          ) : (
            <span className="flex h-20 w-20 items-center justify-center rounded-full border border-dashed border-line text-slate">
              <ImagePlus className="h-6 w-6" aria-hidden />
            </span>
          )}
          <div className="flex flex-col items-start gap-1">
            <label className={`${buttonClass.secondary} cursor-pointer`}>
              {shownPhoto ? "Change photo" : "Add photo"}
              <input type="file" accept="image/*" onChange={pick} className="sr-only" />
            </label>
            {shownPhoto && (
              <button
                type="button"
                onClick={() => {
                  setPhoto(null);
                  setRemovePhoto(true);
                }}
                className="text-xs font-medium text-slate hover:text-error"
              >
                Remove photo
              </button>
            )}
          </div>
        </div>
        <p className="mt-1 text-xs text-slate">A clear photo of their face. Customers see it on the rider card so they know who to expect.</p>
      </div>
      <label className="block">
        <span className="font-medium text-ink">Name</span>
        <input value={draft.name} onChange={set("name")} className={inputClass} autoComplete="off" />
      </label>
      <label className="block">
        <span className="font-medium text-ink">Phone number</span>
        <input value={draft.phone} onChange={set("phone")} inputMode="tel" className={inputClass} autoComplete="off" />
        <span className="mt-1 block text-xs text-slate">Shown on the rider card so customers can call or WhatsApp the rider.</span>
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
        {busy ? "Saving…" : saved ? "Save changes" : "Add rider"}
      </button>
    </form>
  );
}

/** The link riders tap to join in the Forr Riders Telegram bot, where they add their own details and go online. */
function InviteCard() {
  const [invite, reload] = useLoad(useCallback(() => api<{ link: string | null }>("/riders/invite"), []));
  const [copied, setCopied] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (invite.status !== "ready") return null;
  const link = invite.data.link;
  if (!link)
    return (
      <Card className="p-4 text-sm text-slate">
        Riders will be able to join from Telegram once the Forr Riders bot is set up. Until then, add them yourself.
      </Card>
    );

  async function copy() {
    try {
      await navigator.clipboard.writeText(link!);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Couldn't copy. Select the link and copy it yourself.");
    }
  }

  async function reset() {
    if (!window.confirm("Make a new invite link? The current one will stop working. Riders who already joined stay.")) return;
    setBusy(true);
    setError("");
    try {
      await api("/riders/invite/reset", { method: "POST" });
      reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  const message = `Join my delivery riders on Forr. Tap this link to open Telegram and set up: ${link}`;
  return (
    <Card className="space-y-3 p-4 text-sm">
      <div>
        <h2 className="font-semibold text-ink">Invite riders</h2>
        <p className="text-slate">
          Riders tap this link to open the Forr Riders bot in Telegram. They add their own name, phone, vehicle and photo, then tap Go online when they&apos;re ready for
          orders.
        </p>
      </div>
      <div className="flex flex-col gap-2 sm:flex-row">
        <input readOnly value={link} onFocus={(e) => e.target.select()} className={`${inputClass} mt-0 font-mono text-xs`} aria-label="Rider invite link" />
        <div className="flex gap-2">
          <button type="button" onClick={copy} className={buttonClass.secondary}>
            {copied ? <Check className="h-4 w-4" aria-hidden /> : <Copy className="h-4 w-4" aria-hidden />} {copied ? "Copied" : "Copy"}
          </button>
          <a href={`https://wa.me/?text=${encodeURIComponent(message)}`} target="_blank" rel="noopener noreferrer" className={buttonClass.secondary}>
            <Send className="h-4 w-4" aria-hidden /> WhatsApp
          </a>
        </div>
      </div>
      {error && <p className="text-coral">{error}</p>}
      <button type="button" onClick={reset} disabled={busy} className="text-xs font-medium text-slate hover:text-ink">
        Get a new link
      </button>
    </Card>
  );
}

/** Whether paid delivery orders are offered to available riders automatically (services/dispatch.py). */
function DispatchSetting() {
  const [settings, reload] = useLoad(useCallback(() => api<{ auto_dispatch: boolean; bot_ready: boolean }>("/riders/settings"), []));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  if (settings.status !== "ready" || !settings.data.bot_ready) return null;
  const on = settings.data.auto_dispatch;

  async function toggle() {
    setBusy(true);
    setError("");
    try {
      await api("/riders/settings", { method: "PUT", json: { auto_dispatch: !on } });
      reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-4 text-sm">
      <label className="flex items-start gap-3">
        <input type="checkbox" checked={on} disabled={busy} onChange={toggle} className="mt-0.5 rounded border-line text-coral focus:ring-coral" />
        <span>
          <span className="block font-semibold text-ink">Assign delivery orders automatically</span>
          <span className="block text-slate">
            {on
              ? "When a delivery order is paid, Forr offers it in Telegram to the online rider who has waited longest. If they don't accept within 3 minutes, it goes to the next one. You only hear from Forr if nobody is available."
              : "Off: you choose a rider for each order on the Orders page."}
          </span>
        </span>
      </label>
      {error && <p className="mt-2 text-coral">{error}</p>}
    </Card>
  );
}
