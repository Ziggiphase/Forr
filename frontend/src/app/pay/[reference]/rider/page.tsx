"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Loader2, MessageCircle, Phone } from "lucide-react";
import { Panel } from "@/components/pay/Order";
import RiderAvatar from "@/components/pay/RiderAvatar";
import { type DeliveryStatus, type RiderDetails, telLink, whatsappLink } from "@/lib/delivery";

// The rider card: the chat names the rider and links here, instead of sending the rider's photo
// in every message. Open while the order is on its way; it closes once the customer confirms.

type Card = {
  reference: string;
  order_reference: string;
  business_name: string;
  delivery_status: DeliveryStatus;
  rider: RiderDetails;
  rider_photo: string | null;
};

type View = { kind: "loading" } | { kind: "card"; card: Card } | { kind: "closed"; message: string } | { kind: "error" };

const STATUS: Record<string, string> = {
  preparing: "Getting your order ready",
  with_rider: "On the way to you",
  delivered: "Marked as delivered",
};

export default function RiderCardPage() {
  const { reference } = useParams<{ reference: string }>();
  const [view, setView] = useState<View>({ kind: "loading" });

  useEffect(() => {
    let stopped = false;
    (async () => {
      try {
        const res = await fetch(`/api/v1/pay/${reference}/rider`, { cache: "no-store" });
        if (stopped) return;
        if (res.status === 404 || res.status === 410) {
          const body = await res.json().catch(() => ({}));
          return setView({ kind: "closed", message: body.detail ?? "There's no rider for this order." });
        }
        if (!res.ok) throw new Error();
        setView({ kind: "card", card: await res.json() });
      } catch {
        if (!stopped) setView({ kind: "error" });
      }
    })();
    return () => {
      stopped = true;
    };
  }, [reference]);

  if (view.kind === "loading")
    return (
      <Panel>
        <div className="flex justify-center py-10" role="status" aria-label="Loading">
          <Loader2 className="h-8 w-8 animate-spin text-coral" aria-hidden />
        </div>
      </Panel>
    );
  if (view.kind !== "card")
    return (
      <Panel>
        <h1 className="text-xl font-semibold text-ink">Rider card</h1>
        <p className="mt-2 text-sm text-slate" role={view.kind === "error" ? "alert" : undefined}>
          {view.kind === "error" ? "Something went wrong loading the rider's details. Please try again." : view.message}
        </p>
        <Link href={`/pay/${reference}/done`} className="mt-6 flex w-full items-center justify-center rounded-lg border border-line px-5 py-3 text-sm font-semibold text-ink">
          See your order
        </Link>
      </Panel>
    );

  const { card } = view;
  const r = card.rider;
  return (
    <Panel>
      <p className="text-center text-xs text-slate">
        Delivering your order from <span className="font-medium text-ink">{card.business_name}</span>
      </p>
      <div className="mt-5 flex flex-col items-center text-center">
        <RiderAvatar reference={card.reference} name={r.name} photo={card.rider_photo} size="lg" />
        <h1 className="mt-4 text-2xl font-semibold text-ink">{r.name}</h1>
        {card.delivery_status && STATUS[card.delivery_status] && (
          <span className="mt-2 rounded-full bg-mist px-3 py-1 text-xs font-medium text-ink">{STATUS[card.delivery_status]}</span>
        )}
      </div>

      {(r.vehicle || r.plate_number) && (
        <dl className="mt-6 grid grid-cols-2 gap-3 border-t border-line pt-4 text-sm">
          {r.vehicle && (
            <div className={r.plate_number ? "" : "col-span-2"}>
              <dt className="text-xs text-slate">Vehicle</dt>
              <dd className="font-medium text-ink">{r.vehicle}</dd>
            </div>
          )}
          {r.plate_number && (
            <div className={r.vehicle ? "" : "col-span-2"}>
              <dt className="text-xs text-slate">Plate number</dt>
              <dd className="mt-0.5 inline-block rounded border border-ink px-2 py-0.5 font-mono font-semibold tracking-wider text-ink">{r.plate_number}</dd>
            </div>
          )}
        </dl>
      )}

      <div className="mt-6 grid grid-cols-2 gap-3">
        <a href={telLink(r.phone)} className="flex items-center justify-center gap-2 rounded-lg bg-coral px-4 py-3 text-sm font-semibold text-white hover:bg-coral-hover">
          <Phone className="h-4 w-4" aria-hidden /> Call
        </a>
        <a href={whatsappLink(r.phone)} target="_blank" rel="noopener noreferrer" className="flex items-center justify-center gap-2 rounded-lg border border-line px-4 py-3 text-sm font-semibold text-ink">
          <MessageCircle className="h-4 w-4" aria-hidden /> WhatsApp
        </a>
      </div>
      <p className="mt-2 text-center text-sm text-slate">{r.phone}</p>

      <p className="mt-6 rounded-lg bg-mist px-3 py-2 text-xs text-slate">
        Before you take your order, check the rider{r.plate_number ? " and plate number" : ""} match this card. If anything seems wrong, reply in your chat
        with {card.business_name}.
      </p>
      <Link href={`/pay/${card.reference}/done`} className="mt-4 block text-center text-sm font-medium text-coral">
        See your order ({card.order_reference})
      </Link>
    </Panel>
  );
}
