// Shared by the customer Checkout and Receipt pages (no login, order data only).
import type { DeliveryInfo, DeliveryPricing, FulfilmentDetails } from "@/lib/delivery";
import { naira } from "@/lib/format";

export type PublicOrder = DeliveryInfo &
  FulfilmentDetails & {
  offers_pickup: boolean;
  shop_address: string | null;
  order_reference: string;
  reference: string;
  business_name: string;
  items: { name?: string; quantity: number; unit_price_kobo: number }[];
  amount_kobo: number;
  /** The items without delivery. */
  items_kobo: number;
  /** The shop's fees, while the order can still be paid (null when it set none). */
  delivery_pricing: DeliveryPricing | null;
  status: "pending" | "success" | "failed" | "expired";
  created_at: string | null;
  paid_at: string | null;
  chat_link: string | null;
  rider_photo: string | null; // the current photo's id
};

export { naira }; // shows kobo when there are any, like the agent

export const shortRef = (reference: string) => reference.slice(-8).toUpperCase();

/** Fetch a public order endpoint; 404 becomes null so pages can show "not found". */
export async function fetchOrder(path: string): Promise<PublicOrder | null> {
  const res = await fetch(`/api/v1${path}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error("Something went wrong loading your order. Please try again.");
  return res.json();
}

export function Shop({ name }: { name: string }) {
  const initials = name
    .split(/\s+/)
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return (
    <div className="flex items-center gap-3">
      <span className="flex h-11 w-11 items-center justify-center rounded-full bg-ink text-sm font-semibold text-white" aria-hidden>
        {initials}
      </span>
      <div>
        <p className="text-xs text-slate">Order from</p>
        <p className="font-semibold text-ink">{name}</p>
      </div>
    </div>
  );
}

/** The delivery line under the items: the fee, "Free", or a prompt to choose the area. */
export type DeliveryLine = { area: string | null; fee_kobo: number | null };

export function Lines({ order, delivery }: { order: PublicOrder; delivery?: DeliveryLine | null }) {
  // The receipt shows the fee that was charged; checkout passes the one for the area being chosen.
  const line = delivery !== undefined ? delivery : order.fulfilment === "delivery" && order.delivery_fee_kobo !== null ? { area: order.delivery_area, fee_kobo: order.delivery_fee_kobo } : null;
  const total = delivery !== undefined ? order.items_kobo + (delivery?.fee_kobo ?? 0) : order.amount_kobo;
  return (
    <table className="w-full text-left text-sm">
      <tbody className="divide-y divide-line">
        {order.items.map((i, n) => (
          <tr key={n}>
            <td className="py-3 pr-3 text-ink">
              <span className="font-medium">{i.name ?? "Item"}</span>
              <span className="block text-xs text-slate">
                {i.quantity} × {naira(i.unit_price_kobo)}
              </span>
            </td>
            <td className="py-3 text-right align-top font-medium text-ink">{naira(i.quantity * i.unit_price_kobo)}</td>
          </tr>
        ))}
        {line && (
          <>
            <tr>
              <td className="py-3 pr-3 text-slate">Items</td>
              <td className="py-3 text-right text-ink">{naira(order.items_kobo)}</td>
            </tr>
            <tr>
              <td className="py-3 pr-3 text-slate">
                Delivery{line.area && <span className="block text-xs">{line.area}</span>}
              </td>
              <td className="py-3 text-right align-top text-ink">{line.fee_kobo === null ? <span className="text-slate">Choose your area</span> : line.fee_kobo === 0 ? "Free" : naira(line.fee_kobo)}</td>
            </tr>
          </>
        )}
        <tr>
          <td className="pt-4 text-base font-semibold text-ink">Total</td>
          <td className="pt-4 text-right text-base font-semibold text-ink">{naira(total)}</td>
        </tr>
      </tbody>
    </table>
  );
}

export function Panel({ children }: { children: React.ReactNode }) {
  return <div className="mx-auto w-full max-w-md px-4 py-8">{<div className="rounded-2xl border border-line bg-white p-6 shadow-sm">{children}</div>}</div>;
}

export function NotFound() {
  return (
    <Panel>
      <h1 className="text-xl font-semibold text-ink">Order not found</h1>
      <p className="mt-2 text-sm text-slate">This link doesn&apos;t match an order. Check the link in your chat, or ask the shop for a new one.</p>
    </Panel>
  );
}
