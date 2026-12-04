"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { MapPin, Phone, ShoppingBag, Store } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import DeliveryPanel from "@/components/app/orders/DeliveryPanel";
import PayoutAccount from "@/components/app/orders/PayoutAccount";
import { Badge, buttonClass, Card, EmptyState, ErrorState, LoadingCards, NotFoundState, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { type DeliveryInfo, deliveryLabel, type DispatchInfo, type FulfilmentDetails, mapsLink, telLink } from "@/lib/delivery";
import { naira, paymentStatus } from "@/lib/format";
import { businessPath } from "@/lib/site";
import { useLoad } from "@/lib/useLoad";

type Order = DeliveryInfo &
  FulfilmentDetails &
  DispatchInfo & {
  id: string;
  contact_phone: string | null;
  order_reference: string;
  paystack_reference: string;
  amount_kobo: number;
  status: string;
  customer: string | null;
  conversation_id: string | null;
  items: { product_id?: string; name?: string; quantity: number; unit_price_kobo: number }[];
  created_at: string | null;
  paid_at: string | null;
  // Paystack's fee, paid by the business; empty for orders paid before Forr recorded it.
  fee_kobo: number | null;
  payout_kobo: number | null;
};

const FILTERS = [
  { value: "", label: "All" },
  { value: "success", label: "Paid" },
  { value: "pending", label: "Pending" },
  { value: "failed", label: "Failed" },
];

const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-NG", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";

const itemsSummary = (o: Order) =>
  o.items.length ? o.items.map((i) => `${i.quantity} × ${i.name ?? "Product"}`).join(", ") : "Not recorded";

export default function OrdersPage() {
  // useSearchParams needs a Suspense boundary in Next 16.
  return (
    <Suspense>
      <Orders />
    </Suspense>
  );
}

function Orders() {
  const { id } = useParams<{ id: string }>();
  // Set when arriving from the top-bar search: /orders?reference=7K2QX9AB
  const linked = (useSearchParams().get("reference") ?? "").trim();
  const [filter, setFilter] = useState("");
  const [typed, setTyped] = useState(linked);
  const [reference, setReference] = useState(linked);
  const load = useCallback(() => {
    const params = new URLSearchParams();
    if (filter) params.set("status", filter);
    if (reference) params.set("reference", reference);
    const qs = params.toString();
    return api<Order[]>(`/businesses/${id}/orders${qs ? `?${qs}` : ""}`);
  }, [id, filter, reference]);
  const [state, reload] = useLoad(load);
  const [open, setOpen] = useState<Order | null>(null);

  // Wait for a pause in typing before asking the server.
  useEffect(() => {
    const t = setTimeout(() => setReference(typed.trim()), 300);
    return () => clearTimeout(t);
  }, [typed]);

  // A search link that matches exactly one order shows it straight away, until it's closed.
  const [linkClosed, setLinkClosed] = useState(false);
  const linkedOrder =
    !linkClosed && linked && reference === linked && state.status === "ready" && state.data.length === 1 ? state.data[0] : null;
  const shown = open ?? linkedOrder;
  const close = () => {
    setOpen(null);
    setLinkClosed(true);
  };

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      <PageHeader title="Orders & payments" subtitle="Orders your agent took through checkout links in chat." />

      <PayoutAccount businessId={id} />

      <Card>
        <div className="flex flex-wrap items-center gap-2 border-b border-line p-3">
          <div className="flex flex-wrap gap-1" role="tablist" aria-label="Filter orders">
          {FILTERS.map((f) => (
            <button
              key={f.value}
              type="button"
              role="tab"
              aria-selected={filter === f.value}
              onClick={() => setFilter(f.value)}
              className={`rounded-lg px-3 py-1.5 text-sm font-medium ${filter === f.value ? "bg-ink text-white" : "text-ink hover:bg-mist"}`}
            >
              {f.label}
            </button>
          ))}
          </div>
          <input
            type="search"
            value={typed}
            onChange={(e) => setTyped(e.target.value)}
            placeholder="Find by reference, e.g. 7K2QX9AB"
            aria-label="Find an order by its reference"
            className="w-full rounded-lg border-line py-1.5 text-sm placeholder:text-slate focus:border-coral focus:ring-coral sm:ml-auto sm:w-64"
          />
        </div>

        {state.status === "loading" ? (
          <div className="p-4">
            <LoadingCards count={2} />
          </div>
        ) : state.status === "error" ? (
          <div className="p-4">{state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />}</div>
        ) : state.data.length === 0 ? (
          reference ? (
            <p className="px-4 py-10 text-center text-sm text-slate">No order matches &ldquo;{reference}&rdquo;.</p>
          ) : filter ? (
            <p className="px-4 py-10 text-center text-sm text-slate">No {FILTERS.find((f) => f.value === filter)?.label.toLowerCase()} orders.</p>
          ) : (
            <div className="p-4">
              <EmptyState
                icon={<ShoppingBag className="h-8 w-8" aria-hidden />}
                title="No orders yet"
                text="When a customer is ready to buy, your agent sends a checkout link in the chat. Their orders show up here."
              />
            </div>
          )
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[60rem] text-left text-sm">
              <thead className="text-xs text-slate">
                <tr className="border-b border-line">
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-4 py-3 font-medium">Reference</th>
                  <th className="px-4 py-3 font-medium">Customer</th>
                  <th className="px-4 py-3 font-medium">Items</th>
                  <th className="px-4 py-3 font-medium">Amount</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium">Delivery</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {state.data.map((o) => {
                  const s = paymentStatus[o.status] ?? { label: o.status, tone: "muted" as const };
                  return (
                    <tr key={o.id} onClick={() => setOpen(o)} className="cursor-pointer hover:bg-warm/60">
                      <td className="whitespace-nowrap px-4 py-3 text-slate">{when(o.created_at)}</td>
                      <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-ink">{o.order_reference}</td>
                      <td className="px-4 py-3">
                        <button type="button" onClick={() => setOpen(o)} className="text-left font-medium text-ink hover:underline">
                          {o.customer ?? "Customer"}
                        </button>
                      </td>
                      <td className="max-w-xs truncate px-4 py-3 text-slate">{itemsSummary(o)}</td>
                      <td className="px-4 py-3 font-medium text-ink">{naira(o.amount_kobo)}</td>
                      <td className="px-4 py-3">
                        <Badge tone={s.tone}>{s.label}</Badge>
                      </td>
                      <td className="px-4 py-3">
                        {o.status === "success" ? (
                          <Badge tone={orderDelivery(o).tone}>{orderDelivery(o).label}</Badge>
                        ) : (
                          <span className="text-slate">—</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Dialog open={shown !== null} onClose={close} title="Order details">
        {shown && (
          <div className="space-y-5 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-slate">{when(shown.created_at)}</span>
              <Badge tone={(paymentStatus[shown.status] ?? { tone: "muted" }).tone}>{(paymentStatus[shown.status] ?? { label: shown.status }).label}</Badge>
            </div>
            <dl className="grid grid-cols-2 gap-3">
              <div>
                <dt className="text-xs text-slate">Customer</dt>
                <dd className="text-ink">{shown.customer ?? "Customer"}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate">Order reference</dt>
                <dd className="font-mono font-semibold text-ink">{shown.order_reference}</dd>
              </div>
              {shown.paid_at && (
                <div>
                  <dt className="text-xs text-slate">Paid</dt>
                  <dd className="text-ink">{when(shown.paid_at)}</dd>
                </div>
              )}
              <div className="col-span-2">
                <dt className="text-xs text-slate">Paystack reference (for Paystack support)</dt>
                <dd className="break-all font-mono text-xs text-ink">{shown.paystack_reference}</dd>
              </div>
            </dl>
            {shown.items.length > 0 ? (
              <table className="w-full text-left">
                <tbody className="divide-y divide-line">
                  {shown.items.map((i, n) => (
                    <tr key={n}>
                      <td className="py-2 text-ink">
                        {i.quantity} × {i.name ?? "Product"}
                      </td>
                      <td className="py-2 text-right text-ink">{naira(i.quantity * i.unit_price_kobo)}</td>
                    </tr>
                  ))}
                  {shown.fulfilment === "delivery" && shown.delivery_fee_kobo !== null && (
                    <tr>
                      <td className="py-2 text-ink">
                        Delivery{shown.delivery_area && <span className="text-slate"> · {shown.delivery_area}</span>}
                      </td>
                      <td className="py-2 text-right text-ink">{shown.delivery_fee_kobo === 0 ? "Free" : naira(shown.delivery_fee_kobo)}</td>
                    </tr>
                  )}
                  <tr>
                    <td className="py-2 font-semibold text-ink">Total</td>
                    <td className="py-2 text-right font-semibold text-ink">{naira(shown.amount_kobo)}</td>
                  </tr>
                </tbody>
              </table>
            ) : (
              <p className="rounded-lg bg-mist px-3 py-2 text-slate">
                Total {naira(shown.amount_kobo)}. This order is from before Forr recorded items.
              </p>
            )}
            {shown.status === "success" && shown.fee_kobo !== null && shown.payout_kobo !== null && (
              <dl className="space-y-1 rounded-lg bg-mist px-3 py-2">
                <div className="flex justify-between">
                  <dt className="text-slate">Paystack fee</dt>
                  <dd className="text-slate">−{naira(shown.fee_kobo)}</dd>
                </div>
                <div className="flex justify-between font-semibold text-ink">
                  <dt>Paid to your bank</dt>
                  <dd>{naira(shown.payout_kobo)}</dd>
                </div>
              </dl>
            )}
            {shown.fulfilment && <Fulfilment order={shown} />}
            {shown.status === "success" && (
              <DeliveryPanel
                key={shown.id}
                businessId={id}
                orderId={shown.id}
                info={shown}
                fulfilment={shown.fulfilment}
                dispatch={shown}
                onChange={(info) => {
                  setOpen({ ...shown, ...info });
                  reload();
                }}
              />
            )}
            {shown.conversation_id && (
              <Link href={`${businessPath(id, "inbox")}?conversation=${shown.conversation_id}`} className={`${buttonClass.primary} w-full`}>
                Open chat
              </Link>
            )}
          </div>
        )}
      </Dialog>
    </div>
  );
}

/** Delivery or pickup, as the customer gave it at checkout, with the phone number to call. */
function Fulfilment({ order }: { order: Order }) {
  const pickup = order.fulfilment === "pickup";
  return (
    <section className="space-y-2 rounded-xl border border-line p-4" aria-label={pickup ? "Pickup" : "Delivery address"}>
      <h3 className="flex items-center gap-2 font-semibold text-ink">
        {pickup ? <Store className="h-4 w-4 text-slate" aria-hidden /> : <MapPin className="h-4 w-4 text-slate" aria-hidden />}
        {pickup ? "Customer is picking it up" : "Deliver to"}
      </h3>
      {!pickup && order.delivery_address && (
        <p className="text-ink">
          {order.delivery_address}
          {order.delivery_landmark && <span className="block text-slate">Landmark: {order.delivery_landmark}</span>}
          <a href={mapsLink(order.delivery_address, order.delivery_landmark)} target="_blank" rel="noopener noreferrer" className="mt-1 block text-xs font-medium text-coral hover:underline">
            Open in Google Maps
          </a>
        </p>
      )}
      {pickup && order.pickup_address && <p className="text-slate">From {order.pickup_address}</p>}
      {order.delivery_note && <p className="rounded-lg bg-mist px-3 py-2 text-ink">&ldquo;{order.delivery_note}&rdquo;</p>}
      {order.contact_phone && (
        <a href={telLink(order.contact_phone)} className="inline-flex items-center gap-1.5 font-medium text-coral">
          <Phone className="h-4 w-4" aria-hidden /> {order.contact_phone}
        </a>
      )}
    </section>
  );
}

/** The Delivery column: the step, or where automatic dispatch has got to. */
function orderDelivery(o: Order) {
  if (o.delivery_status === null && o.offered_to) return { label: `Offered to ${o.offered_to}`, tone: "muted" as const };
  if (o.delivery_status === null && o.awaiting_rider_since) return { label: "Waiting for a rider", tone: "attention" as const };
  return deliveryLabel(o.delivery_status, o.fulfilment);
}
