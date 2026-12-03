"use client";

import { useState } from "react";
import Link from "next/link";
import { Check, MapPin, Phone, Store } from "lucide-react";
import { telLink, vehicleLine } from "@/lib/delivery";
import type { PublicOrder } from "./Order";
import RiderAvatar from "./RiderAvatar";

// The customer's view of delivery on their receipt: where the order is, who's bringing it,
// and the button that completes the order once they have it.

const STEPS = [
  { key: "paid", label: "Paid" },
  { key: "preparing", label: "Getting ready" },
  { key: "with_rider", label: "On the way" },
  { key: "received", label: "Received" },
] as const;

function reached(order: PublicOrder): number {
  switch (order.delivery_status) {
    case "received":
      return 3;
    case "with_rider":
    case "delivered":
      return 2;
    case "preparing":
      return 1;
    default:
      return 0;
  }
}

/** Where the order is going (or where to collect it), as the customer gave it at checkout. */
function Destination({ order }: { order: PublicOrder }) {
  if (order.fulfilment === "pickup")
    return (
      <p className="mt-4 flex items-start gap-2 rounded-lg bg-mist px-3 py-2 text-sm text-ink">
        <Store className="mt-0.5 h-4 w-4 shrink-0 text-slate" aria-hidden />
        <span>
          Pick up from {order.business_name}
          {order.pickup_address && ` at ${order.pickup_address}`}. Show your order reference when you collect it.
        </span>
      </p>
    );
  if (order.fulfilment === "delivery" && order.delivery_address)
    return (
      <p className="mt-4 flex items-start gap-2 rounded-lg bg-mist px-3 py-2 text-sm text-ink">
        <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-slate" aria-hidden />
        <span>
          Delivering to {order.delivery_address}
          {order.delivery_landmark && <span className="text-slate"> ({order.delivery_landmark})</span>}
        </span>
      </p>
    );
  return null;
}

export default function DeliveryTracker({ order, onChange }: { order: PublicOrder; onChange: (o: PublicOrder) => void }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const at = reached(order);
  const canConfirm = order.delivery_status === "with_rider" || order.delivery_status === "delivered";

  async function confirm() {
    setBusy(true);
    setError("");
    try {
      const res = await fetch(`/api/v1/pay/${order.reference}/received`, { method: "POST" });
      if (!res.ok) throw new Error();
      onChange(await res.json());
    } catch {
      setError("We couldn't save that. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  // A pickup order has no rider steps: the shop marks it collected.
  if (order.fulfilment === "pickup" && !order.rider)
    return (
      <section className="mt-6 border-t border-line pt-4" aria-label="Pickup">
        {order.delivery_status === "received" ? (
          <p className="text-center text-sm font-medium text-ink">You&apos;ve collected this order. Thank you, it&apos;s complete.</p>
        ) : (
          <Destination order={order} />
        )}
      </section>
    );

  return (
    <section className="mt-6 border-t border-line pt-4" aria-label="Delivery">
      <ol className="grid grid-cols-4 gap-1 text-center text-xs">
        {STEPS.map((s, i) => (
          <li key={s.key} className="flex flex-col items-center gap-1.5" aria-current={i === at ? "step" : undefined}>
            <span
              className={`flex h-7 w-7 items-center justify-center rounded-full border-2 ${
                i <= at ? "border-coral bg-coral text-white" : "border-line bg-white text-slate"
              }`}
            >
              {i <= at ? <Check className="h-4 w-4" aria-hidden /> : i + 1}
            </span>
            <span className={i <= at ? "font-medium text-ink" : "text-slate"}>{s.label}</span>
          </li>
        ))}
      </ol>

      {order.delivery_status !== "received" && <Destination order={order} />}

      {order.rider && order.delivery_status !== "received" && (
        <div className="mt-4 flex gap-3 rounded-lg bg-mist px-3 py-3 text-sm">
          <RiderAvatar reference={order.reference} name={order.rider.name} photo={order.rider_photo} size="sm" />
          <div className="min-w-0">
            <p className="text-xs text-slate">Your rider</p>
            <p className="font-semibold text-ink">{order.rider.name}</p>
            {vehicleLine(order.rider) && <p className="text-slate">{vehicleLine(order.rider)}</p>}
            <a href={telLink(order.rider.phone)} className="mt-1 inline-flex items-center gap-1.5 font-medium text-coral">
              <Phone className="h-4 w-4" aria-hidden /> {order.rider.phone}
            </a>
            <Link href={`/pay/${order.reference}/rider`} className="mt-1 block text-xs font-medium text-slate underline">
              Open rider card
            </Link>
          </div>
        </div>
      )}

      {order.delivery_status === "received" ? (
        <p className="mt-4 text-center text-sm font-medium text-ink">You confirmed you received it. Thank you, this order is complete.</p>
      ) : order.delivery_status === null ? (
        <p className="mt-4 text-center text-sm text-slate">{order.business_name} will message you when a rider is on the way.</p>
      ) : null}

      {canConfirm && (
        <>
          <button
            type="button"
            onClick={confirm}
            disabled={busy}
            className="mt-4 flex w-full items-center justify-center rounded-lg bg-coral px-5 py-3.5 text-base font-semibold text-white hover:bg-coral-hover disabled:opacity-60"
          >
            {busy ? "Saving…" : "I've received my order"}
          </button>
          <p className="mt-2 text-center text-xs text-slate">Only tap this once you have it. If something&apos;s wrong, reply in your chat instead.</p>
        </>
      )}
      {error && (
        <p className="mt-2 text-center text-sm text-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}
