"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { CheckCircle2 } from "lucide-react";
import { Badge, buttonClass, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { type DeliveryInfo, deliveryLabel, type DispatchInfo, type Fulfilment, type Rider, riderStatus, vehicleLine } from "@/lib/delivery";
import { useLoad } from "@/lib/useLoad";

const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-NG", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";

/** The delivery steps of one paid order, in the Order details dialog. The customer is messaged at each step. */
export default function DeliveryPanel({
  businessId,
  orderId,
  info,
  fulfilment,
  dispatch,
  onChange,
}: {
  dispatch?: DispatchInfo;
  businessId: string;
  orderId: string;
  info: DeliveryInfo;
  fulfilment: Fulfilment;
  onChange: (info: DeliveryInfo) => void;
}) {
  const status = info.delivery_status;
  const pickup = fulfilment === "pickup" && !info.rider;
  const choosing = !pickup && (status === null || status === "preparing");
  const [riders] = useLoad(useCallback(() => (choosing ? api<Rider[]>("/riders") : Promise.resolve([] as Rider[])), [choosing]));
  const [picked, setPicked] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function move(next: "preparing" | "with_rider" | "delivered" | "received") {
    const riderId = picked || undefined;
    if ((next === "preparing" || next === "with_rider") && !riderId && !info.rider) return setError("Choose a rider first.");
    if (next === "delivered" && !window.confirm("Mark as delivered without the customer confirming? They'll be asked to confirm, or to reply if they didn't get it.")) return;
    setBusy(true);
    setError("");
    try {
      const res = await api<DeliveryInfo>(`/businesses/${businessId}/orders/${orderId}/delivery`, {
        method: "POST",
        json: { status: next, rider_id: riderId ?? null },
      });
      setPicked("");
      onChange(res);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  const label =
    status === null && dispatch?.offered_to
      ? { label: "Offered", tone: "muted" as const }
      : status === null && dispatch?.awaiting_rider_since
        ? { label: "Waiting for a rider", tone: "attention" as const }
        : deliveryLabel(status, pickup ? "pickup" : null);
  if (pickup)
    return (
      <section className="space-y-3 rounded-xl border border-line p-4" aria-label="Pickup">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-ink">Pickup</h3>
          <Badge tone={label.tone}>{label.label}</Badge>
        </div>
        {status === "received" ? (
          <p className="flex items-start gap-2 rounded-lg bg-mist px-3 py-2 text-ink">
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" aria-hidden />
            Collected {when(info.received_at)}. This order is complete.
          </p>
        ) : (
          <>
            <p className="text-slate">When the customer collects it, mark it collected. They&apos;ll get a thank-you in their chat.</p>
            {error && <p className="text-coral">{error}</p>}
            <button type="button" disabled={busy} onClick={() => move("received")} className={buttonClass.primary}>
              Mark collected
            </button>
          </>
        )}
      </section>
    );

  return (
    <section className="space-y-3 rounded-xl border border-line p-4" aria-label="Delivery">
      <div className="flex items-center justify-between">
        <h3 className="font-semibold text-ink">Delivery</h3>
        <Badge tone={label.tone}>{label.label}</Badge>
      </div>

      {status === "received" ? (
        <p className="flex items-start gap-2 rounded-lg bg-mist px-3 py-2 text-ink">
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" aria-hidden />
          The customer confirmed they received it {when(info.received_at)}. This order is complete.
        </p>
      ) : status === "delivered" ? (
        <p className="rounded-lg bg-mist px-3 py-2 text-slate">
          You marked it delivered. Waiting for the customer to confirm; they were asked to reply if they didn&apos;t get it.
        </p>
      ) : status === "with_rider" ? (
        <p className="text-slate">With the rider. The customer was sent a link to confirm when it arrives.</p>
      ) : status === "preparing" ? (
        <p className="text-slate">The customer has the rider&apos;s details. Mark it handed over when the rider leaves.</p>
      ) : (
        <>
          {dispatch?.offered_to ? (
            <p className="rounded-lg bg-mist px-3 py-2 text-ink">
              Offered to <span className="font-medium">{dispatch.offered_to}</span> in Telegram, waiting for them to accept
              {dispatch.offer_expires_at && ` (until ${new Date(dispatch.offer_expires_at).toLocaleTimeString("en-NG", { hour: "2-digit", minute: "2-digit" })})`}. If
              they don&apos;t, it goes to the next available rider.
            </p>
          ) : dispatch?.awaiting_rider_since ? (
            <p className="rounded-lg bg-coral-tint px-3 py-2 text-ink">No rider is available. It goes to the first rider who comes online.</p>
          ) : null}
          <p className="text-slate">
            {dispatch?.offered_to || dispatch?.awaiting_rider_since ? "Or choose a rider yourself" : "Paid and ready to send. Choose who's delivering it"}; the customer gets
            their name and a link to their rider card.
          </p>
        </>
      )}

      {info.rider && (
        <p className="text-ink">
          <span className="font-medium">{info.rider.name}</span> · {info.rider.phone}
          {vehicleLine(info.rider) && <span className="text-slate"> · {vehicleLine(info.rider)}</span>}
        </p>
      )}

      {choosing &&
        (riders.status === "ready" && riders.data.length === 0 ? (
          <p className="text-slate">
            You haven&apos;t added any riders.{" "}
            <Link href="/dashboard/riders" className="font-medium text-coral hover:underline">
              Add a rider
            </Link>
          </p>
        ) : (
          <label className="block">
            <span className="text-xs text-slate">{info.rider ? "Change rider" : "Rider"}</span>
            <select value={picked} onChange={(e) => setPicked(e.target.value)} className={inputClass} disabled={riders.status !== "ready"}>
              <option value="">{riders.status === "loading" ? "Loading riders…" : info.rider ? "Keep the same rider" : "Choose a rider"}</option>
              {riders.status === "ready" &&
                riders.data.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name} · {r.phone}
                    {r.telegram_connected ? ` · ${riderStatus(r).label}` : ""}
                  </option>
                ))}
            </select>
          </label>
        ))}

      {error && <p className="text-coral">{error}</p>}

      <div className="flex flex-wrap gap-2">
        {status === null && (
          <button type="button" disabled={busy} onClick={() => move("preparing")} className={buttonClass.secondary}>
            About to hand over
          </button>
        )}
        {status === "preparing" && picked && (
          <button type="button" disabled={busy} onClick={() => move("preparing")} className={buttonClass.secondary}>
            Change rider
          </button>
        )}
        {choosing && (
          <button type="button" disabled={busy} onClick={() => move("with_rider")} className={buttonClass.primary}>
            Handed to rider
          </button>
        )}
        {status === "with_rider" && (
          <button type="button" disabled={busy} onClick={() => move("delivered")} className={buttonClass.secondary}>
            Mark delivered
          </button>
        )}
      </div>
    </section>
  );
}
