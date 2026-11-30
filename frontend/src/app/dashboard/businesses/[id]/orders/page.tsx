"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useState } from "react";
import { ShoppingBag } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import PayoutAccount from "@/components/app/orders/PayoutAccount";
import { Badge, buttonClass, Card, EmptyState, ErrorState, LoadingCards, NotFoundState, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { naira, paymentStatus } from "@/lib/format";
import { businessPath } from "@/lib/site";
import { useLoad } from "@/lib/useLoad";

type Order = {
  id: string;
  reference: string;
  amount_kobo: number;
  status: string;
  customer: string | null;
  conversation_id: string | null;
  items: { product_id?: string; name?: string; quantity: number; unit_price_kobo: number }[];
  created_at: string | null;
  paid_at: string | null;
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
  const { id } = useParams<{ id: string }>();
  const [filter, setFilter] = useState("");
  const load = useCallback(() => api<Order[]>(`/businesses/${id}/orders${filter ? `?status=${filter}` : ""}`), [id, filter]);
  const [state, reload] = useLoad(load);
  const [open, setOpen] = useState<Order | null>(null);

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      <PageHeader title="Orders & payments" subtitle="Orders your agent took through checkout links in chat." />

      <PayoutAccount businessId={id} />

      <Card>
        <div className="flex flex-wrap gap-1 border-b border-line p-3" role="tablist" aria-label="Filter orders">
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

        {state.status === "loading" ? (
          <div className="p-4">
            <LoadingCards count={2} />
          </div>
        ) : state.status === "error" ? (
          <div className="p-4">{state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />}</div>
        ) : state.data.length === 0 ? (
          filter ? (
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
            <table className="w-full min-w-[44rem] text-left text-sm">
              <thead className="text-xs text-slate">
                <tr className="border-b border-line">
                  <th className="px-4 py-3 font-medium">Date</th>
                  <th className="px-4 py-3 font-medium">Customer</th>
                  <th className="px-4 py-3 font-medium">Items</th>
                  <th className="px-4 py-3 font-medium">Amount</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {state.data.map((o) => {
                  const s = paymentStatus[o.status] ?? { label: o.status, tone: "muted" as const };
                  return (
                    <tr key={o.id} onClick={() => setOpen(o)} className="cursor-pointer hover:bg-warm/60">
                      <td className="whitespace-nowrap px-4 py-3 text-slate">{when(o.created_at)}</td>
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
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Dialog open={open !== null} onClose={() => setOpen(null)} title="Order details">
        {open && (
          <div className="space-y-5 text-sm">
            <div className="flex items-center justify-between">
              <span className="text-slate">{when(open.created_at)}</span>
              <Badge tone={(paymentStatus[open.status] ?? { tone: "muted" }).tone}>{(paymentStatus[open.status] ?? { label: open.status }).label}</Badge>
            </div>
            <dl className="grid grid-cols-2 gap-3">
              <div>
                <dt className="text-xs text-slate">Customer</dt>
                <dd className="text-ink">{open.customer ?? "Customer"}</dd>
              </div>
              <div>
                <dt className="text-xs text-slate">Paystack reference</dt>
                <dd className="break-all font-mono text-xs text-ink">{open.reference}</dd>
              </div>
              {open.paid_at && (
                <div>
                  <dt className="text-xs text-slate">Paid</dt>
                  <dd className="text-ink">{when(open.paid_at)}</dd>
                </div>
              )}
            </dl>
            {open.items.length > 0 ? (
              <table className="w-full text-left">
                <tbody className="divide-y divide-line">
                  {open.items.map((i, n) => (
                    <tr key={n}>
                      <td className="py-2 text-ink">
                        {i.quantity} × {i.name ?? "Product"}
                      </td>
                      <td className="py-2 text-right text-ink">{naira(i.quantity * i.unit_price_kobo)}</td>
                    </tr>
                  ))}
                  <tr>
                    <td className="py-2 font-semibold text-ink">Total</td>
                    <td className="py-2 text-right font-semibold text-ink">{naira(open.amount_kobo)}</td>
                  </tr>
                </tbody>
              </table>
            ) : (
              <p className="rounded-lg bg-mist px-3 py-2 text-slate">
                Total {naira(open.amount_kobo)}. This order is from before Forr recorded items.
              </p>
            )}
            {open.conversation_id && (
              <Link href={`${businessPath(id, "inbox")}?conversation=${open.conversation_id}`} className={`${buttonClass.primary} w-full`}>
                Open chat
              </Link>
            )}
          </div>
        )}
      </Dialog>
    </div>
  );
}
