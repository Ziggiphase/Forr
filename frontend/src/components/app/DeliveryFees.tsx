"use client";

import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { buttonClass, Card, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import type { DeliveryPricing } from "@/lib/delivery";
import type { Business } from "@/lib/types";

// Business Settings: delivery fees by area. Checkout adds the fee for the area the customer
// chooses, and the agent quotes the same list in chat (backend: services/delivery_pricing.py).

type Row = { id?: string; name: string; fee: string };

const toNaira = (kobo: number | null | undefined) => (kobo == null ? "" : String(kobo / 100));

/** "1,500" or "1500.50" -> kobo; null when it isn't an amount. */
function toKobo(text: string): number | null {
  const clean = text.replace(/[,\s₦]/g, "");
  if (!/^\d+(\.\d{1,2})?$/.test(clean)) return null;
  return Math.round(Number(clean) * 100);
}

export default function DeliveryFees({ business }: { business: Business }) {
  const start = business.delivery_pricing;
  const [rows, setRows] = useState<Row[]>(start?.zones.map((z) => ({ id: z.id, name: z.name, fee: toNaira(z.fee_kobo) })) ?? []);
  const [elsewhereOn, setElsewhereOn] = useState(start?.elsewhere_kobo != null);
  const [elsewhere, setElsewhere] = useState(toNaira(start?.elsewhere_kobo));
  const [freeOn, setFreeOn] = useState(start?.free_over_kobo != null);
  const [freeOver, setFreeOver] = useState(toNaira(start?.free_over_kobo));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const change = (n: number, key: "name" | "fee", value: string) => {
    setRows(rows.map((r, i) => (i === n ? { ...r, [key]: value } : r)));
    setMessage(null);
  };

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    const filled = rows.filter((r) => r.name.trim() || r.fee.trim());
    const zones = [];
    for (const r of filled) {
      const fee = toKobo(r.fee);
      if (!r.name.trim()) return setMessage({ ok: false, text: "Give every fee an area name." });
      if (fee === null) return setMessage({ ok: false, text: `Enter the fee for ${r.name.trim()} in naira, e.g. 1500.` });
      zones.push({ id: r.id, name: r.name.trim(), fee_kobo: fee });
    }
    const elsewhereKobo = elsewhereOn ? toKobo(elsewhere) : null;
    if (elsewhereOn && elsewhereKobo === null) return setMessage({ ok: false, text: "Enter the fee for anywhere else in naira, e.g. 3000." });
    const freeKobo = freeOn ? toKobo(freeOver) : null;
    if (freeOn && !freeKobo) return setMessage({ ok: false, text: "Enter the order amount for free delivery in naira, e.g. 50000." });
    const body: DeliveryPricing = { zones, elsewhere_kobo: elsewhereKobo, free_over_kobo: freeKobo };
    setBusy(true);
    try {
      const saved = await api<Business>(`/businesses/${business.id}/delivery-pricing`, { method: "PUT", json: body });
      const p = saved.delivery_pricing;
      // The server gives new areas their ids; keep them so the next save edits the same areas.
      setRows(p ? p.zones.map((z) => ({ id: z.id, name: z.name, fee: toNaira(z.fee_kobo) })) : []);
      setMessage({ ok: true, text: p ? "Saved. Checkout and your agent use these fees now." : "Saved. Checkout won't add a delivery fee." });
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <h2 className="font-semibold text-ink">Delivery fees</h2>
      <p className="mt-1 text-sm text-slate">
        Customers choose their area at checkout and the fee is added to what they pay. Your agent quotes the same fees in chat. Leave the list empty to charge no delivery fee.
      </p>
      <form onSubmit={save} noValidate className="mt-5 space-y-5">
        <fieldset className="space-y-2">
          <legend className="sr-only">Areas and fees</legend>
          {rows.length > 0 && (
            <div className="grid grid-cols-[1fr_8rem_2.25rem] gap-2 text-xs font-medium text-slate">
              <span>Area</span>
              <span>Fee (₦)</span>
            </div>
          )}
          {rows.map((r, n) => (
            <div key={r.id ?? `new-${n}`} className="grid grid-cols-[1fr_8rem_2.25rem] items-center gap-2">
              <input value={r.name} onChange={(e) => change(n, "name", e.target.value)} placeholder="e.g. Yaba, Surulere" aria-label={`Area ${n + 1}`} className={`${inputClass} mt-0`} maxLength={80} />
              <input value={r.fee} onChange={(e) => change(n, "fee", e.target.value)} inputMode="decimal" placeholder="1500" aria-label={`Fee for area ${n + 1}`} className={`${inputClass} mt-0`} />
              <button
                type="button"
                onClick={() => {
                  setRows(rows.filter((_, i) => i !== n));
                  setMessage(null);
                }}
                aria-label={`Remove ${r.name || `area ${n + 1}`}`}
                className="flex h-9 w-9 items-center justify-center rounded-lg text-slate hover:bg-mist hover:text-error"
              >
                <Trash2 className="h-4 w-4" aria-hidden />
              </button>
            </div>
          ))}
          <button type="button" onClick={() => setRows([...rows, { name: "", fee: "" }])} className={buttonClass.secondary}>
            <Plus className="h-4 w-4" aria-hidden /> Add an area
          </button>
          <p className="text-xs text-slate">Areas with the same fee can share a line, e.g. &quot;Yaba, Surulere, Ebute Metta&quot;.</p>
        </fieldset>

        <div className="space-y-2 border-t border-line pt-5">
          <label className="flex items-start gap-3 text-sm text-ink">
            <input type="checkbox" checked={elsewhereOn} onChange={(e) => setElsewhereOn(e.target.checked)} className="mt-0.5 rounded border-line text-coral focus:ring-coral" />
            <span>
              Deliver anywhere else too
              <span className="block text-xs text-slate">Off: customers outside your areas are asked to pick up or ask in the chat.</span>
            </span>
          </label>
          {elsewhereOn && (
            <label className="ml-7 block max-w-xs text-sm text-ink">
              Fee for anywhere else (₦)
              <input value={elsewhere} onChange={(e) => setElsewhere(e.target.value)} inputMode="decimal" placeholder="3000" className={inputClass} />
            </label>
          )}
        </div>

        <div className="space-y-2">
          <label className="flex items-start gap-3 text-sm text-ink">
            <input type="checkbox" checked={freeOn} onChange={(e) => setFreeOn(e.target.checked)} className="mt-0.5 rounded border-line text-coral focus:ring-coral" />
            <span>
              Free delivery on bigger orders
              <span className="block text-xs text-slate">When the items cost at least this much, delivery is free.</span>
            </span>
          </label>
          {freeOn && (
            <label className="ml-7 block max-w-xs text-sm text-ink">
              Items cost at least (₦)
              <input value={freeOver} onChange={(e) => setFreeOver(e.target.value)} inputMode="decimal" placeholder="50000" className={inputClass} />
            </label>
          )}
        </div>

        {message && (
          <p className={`rounded-lg px-3 py-2 text-sm ${message.ok ? "bg-sky-tint text-ink" : "bg-error-container text-error"}`} role={message.ok ? "status" : "alert"}>
            {message.text}
          </p>
        )}
        <button type="submit" disabled={busy} className={buttonClass.primary}>
          {busy ? "Saving…" : "Save delivery fees"}
        </button>
      </form>
    </Card>
  );
}
