"use client";

import { Bike, Store } from "lucide-react";
import { type DeliveryPricing, deliveryFee, ELSEWHERE } from "@/lib/delivery";
import { naira } from "@/lib/format";

// The delivery part of checkout: delivery or pickup, where to (and the area, when the shop
// charges delivery by area), and a number to call.
// Remembered on this device so a returning customer doesn't type it again.

export type DeliveryDraft = { fulfilment: "delivery" | "pickup"; area: string; address: string; landmark: string; phone: string; note: string };

const SAVED = "forr.delivery";
const field = "mt-1 w-full rounded-lg border-line text-base focus:border-coral focus:ring-coral";

/** An area id the shop still prices (areas belong to one shop, and owners edit their list). */
const knownArea = (pricing: DeliveryPricing | null, area: unknown) =>
  typeof area === "string" && pricing && (pricing.zones.some((z) => z.id === area) || (area === ELSEWHERE && pricing.elsewhere_kobo !== null)) ? area : "";

export function savedDelivery(offersPickup: boolean, pricing: DeliveryPricing | null): DeliveryDraft {
  const empty: DeliveryDraft = { fulfilment: "delivery", area: "", address: "", landmark: "", phone: "", note: "" };
  if (typeof window === "undefined") return empty;
  try {
    const saved = JSON.parse(window.localStorage.getItem(SAVED) ?? "{}");
    return { ...empty, area: knownArea(pricing, saved.area), address: saved.address ?? "", landmark: saved.landmark ?? "", phone: saved.phone ?? "", fulfilment: offersPickup && saved.fulfilment === "pickup" ? "pickup" : "delivery" };
  } catch {
    return empty;
  }
}

export function rememberDelivery(d: DeliveryDraft) {
  try {
    window.localStorage.setItem(SAVED, JSON.stringify({ fulfilment: d.fulfilment, area: d.area, address: d.address, landmark: d.landmark, phone: d.phone }));
  } catch {
    // Private browsing: nothing to remember, checkout still works.
  }
}

/** The first thing wrong with the details, or "" when they're fine. Same rules as the backend. */
export function deliveryProblem(d: DeliveryDraft, pricing: DeliveryPricing | null): string {
  if (d.fulfilment === "delivery" && pricing && !knownArea(pricing, d.area)) return "Choose your delivery area.";
  if (d.fulfilment === "delivery" && d.address.trim().length < 8) return "Enter the full delivery address: house number, street and area.";
  const digits = d.phone.replace(/\D/g, "");
  if (digits.length < 7 || digits.length > 15 || /[^\d+\s()-]/.test(d.phone)) return "Enter a phone number we can call.";
  return "";
}

export function deliveryPayload(d: DeliveryDraft) {
  const delivery = d.fulfilment === "delivery";
  return {
    fulfilment: d.fulfilment,
    area: delivery ? d.area || null : null,
    address: delivery ? d.address.trim() : null,
    landmark: delivery ? d.landmark.trim() || null : null,
    phone: d.phone.trim(),
    note: d.note.trim() || null,
  };
}

export default function DeliveryForm({
  draft,
  onChange,
  offersPickup,
  shopAddress,
  shopName,
  pricing,
  itemsKobo,
}: {
  draft: DeliveryDraft;
  pricing: DeliveryPricing | null;
  itemsKobo: number;
  onChange: (d: DeliveryDraft) => void;
  offersPickup: boolean;
  shopAddress: string | null;
  shopName: string;
}) {
  const set = (key: keyof DeliveryDraft) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => onChange({ ...draft, [key]: e.target.value });
  const delivery = draft.fulfilment === "delivery";
  const choice = (value: DeliveryDraft["fulfilment"], label: string, Icon: typeof Bike) => (
    <label
      className={`flex cursor-pointer items-center justify-center gap-2 rounded-lg border px-3 py-3 text-sm font-semibold ${
        draft.fulfilment === value ? "border-coral bg-coral-tint text-ink" : "border-line text-slate"
      }`}
    >
      <input type="radio" name="fulfilment" value={value} checked={draft.fulfilment === value} onChange={() => onChange({ ...draft, fulfilment: value })} className="sr-only" />
      <Icon className="h-4 w-4" aria-hidden /> {label}
    </label>
  );

  return (
    <div className="space-y-4">
      {offersPickup ? (
        <fieldset>
          <legend className="text-sm font-medium text-ink">How do you want to get it?</legend>
          <div className="mt-1 grid grid-cols-2 gap-2">
            {choice("delivery", "Delivery", Bike)}
            {choice("pickup", "Pick up", Store)}
          </div>
        </fieldset>
      ) : (
        <p className="text-sm font-medium text-ink">Where should we deliver it?</p>
      )}

      {delivery ? (
        <>
          {pricing && <AreaPicker pricing={pricing} area={draft.area} onChange={set("area")} itemsKobo={itemsKobo} offersPickup={offersPickup} />}
          <label className="block text-sm font-medium text-ink">
            Delivery address
            <textarea value={draft.address} onChange={set("address")} rows={2} autoComplete="street-address" placeholder="House number, street and area" className={field} />
          </label>
          <label className="block text-sm font-medium text-ink">
            Nearest landmark <span className="font-normal text-slate">(optional)</span>
            <input value={draft.landmark} onChange={set("landmark")} placeholder="e.g. Opposite First Bank, near Total filling station" className={field} />
          </label>
        </>
      ) : (
        <p className="rounded-lg bg-mist px-3 py-2 text-sm text-ink">
          Pick up from <span className="font-semibold">{shopName}</span>
          {shopAddress && (
            <>
              {" "}
              at <span className="font-semibold">{shopAddress}</span>
            </>
          )}
          .
        </p>
      )}

      <label className="block text-sm font-medium text-ink">
        Phone number
        <input type="tel" inputMode="tel" autoComplete="tel" value={draft.phone} onChange={set("phone")} placeholder="0803 000 0000" className={field} />
        <span className="mt-1 block text-xs font-normal text-slate">{delivery ? "So the rider can reach you." : `So ${shopName} can reach you.`} Only the shop and rider see it.</span>
      </label>
      <label className="block text-sm font-medium text-ink">
        {delivery ? "Note for the rider" : "Note for the shop"} <span className="font-normal text-slate">(optional)</span>
        <input value={draft.note} onChange={set("note")} placeholder={delivery ? "e.g. Call when you get to the gate" : "e.g. I'll come after 5pm"} className={field} />
      </label>
    </div>
  );
}

function AreaPicker({
  pricing,
  area,
  onChange,
  itemsKobo,
  offersPickup,
}: {
  pricing: DeliveryPricing;
  area: string;
  onChange: (e: React.ChangeEvent<HTMLSelectElement>) => void;
  itemsKobo: number;
  offersPickup: boolean;
}) {
  const free = pricing.free_over_kobo !== null && itemsKobo >= pricing.free_over_kobo;
  const price = (id: string) => {
    const fee = deliveryFee(pricing, id, itemsKobo);
    return fee === null ? "" : fee === 0 ? "Free" : naira(fee);
  };
  return (
    <label className="block text-sm font-medium text-ink">
      Delivery area
      <select value={area} onChange={onChange} className={field}>
        <option value="" disabled>
          Choose your area
        </option>
        {pricing.zones.map((z) => (
          <option key={z.id} value={z.id}>
            {z.name} · {price(z.id!)}
          </option>
        ))}
        {pricing.elsewhere_kobo !== null && <option value={ELSEWHERE}>Somewhere else · {price(ELSEWHERE)}</option>}
      </select>
      <span className="mt-1 block text-xs font-normal text-slate">
        {free
          ? "Delivery is free for this order."
          : pricing.free_over_kobo !== null
            ? `Free delivery when your items cost ${naira(pricing.free_over_kobo)} or more.`
            : null}
        {pricing.elsewhere_kobo === null && <> Area not listed? {offersPickup ? "Choose Pick up, or ask" : "Ask"} in the chat.</>}
      </span>
    </label>
  );
}
