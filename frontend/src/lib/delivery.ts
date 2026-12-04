// Delivery after payment (backend: services/delivery.py).

export type Rider = {
  id: string;
  name: string;
  phone: string;
  vehicle: string | null;
  plate_number: string | null;
  photo_id: string | null;
  /** Set by the rider in the Forr Riders bot; busy = on a delivery. */
  status: "available" | "busy" | "offline";
  /** Joined (or linked) through the bot, so they can say when they're available. */
  telegram_connected: boolean;
};
/** The rider as the customer was told, saved on the order. */
export type RiderDetails = Pick<Rider, "name" | "phone" | "vehicle" | "plate_number">;

/** The owner's view of a rider's photo; the id in the query makes a new photo show at once. */
export const riderPhotoUrl = (r: Rider) => (r.photo_id ? `/api/v1/riders/${r.id}/photo?v=${r.photo_id}` : null);

/** The customer's view: the photo of the rider bringing this order (photoId keeps a new photo from being cached as the old one). */
export const orderRiderPhotoUrl = (reference: string, photoId: string) => `/api/v1/pay/${reference}/rider/photo?v=${photoId}`;

/** "tel:" link for a phone number as typed ("0803 000 0000"). */
export const telLink = (phone: string) => `tel:${phone.replace(/[^\d+]/g, "")}`;

/** What the customer chose at checkout. null for orders from before checkout asked. */
export type Fulfilment = "delivery" | "pickup" | null;

export type FulfilmentDetails = {
  fulfilment: Fulfilment;
  delivery_address: string | null;
  delivery_landmark: string | null;
  delivery_note: string | null;
  pickup_address: string | null;
  /** null when the shop hadn't set delivery fees; 0 for pickup or free delivery. */
  delivery_fee_kobo: number | null;
  delivery_area: string | null;
};

/** The shop's delivery fees by area (backend: services/delivery_pricing.py). */
export type DeliveryZone = { id?: string; name: string; fee_kobo: number };
export type DeliveryPricing = { zones: DeliveryZone[]; elsewhere_kobo: number | null; free_over_kobo: number | null };

/** What the checkout's area picker sends for an area that isn't listed. */
export const ELSEWHERE = "elsewhere";

/** The fee for an area, the same way checkout charges it; null when the area isn't one the shop delivers to. */
export function deliveryFee(pricing: DeliveryPricing, area: string, itemsKobo: number): number | null {
  const fee = area === ELSEWHERE ? pricing.elsewhere_kobo : (pricing.zones.find((z) => z.id === area)?.fee_kobo ?? null);
  if (fee === null) return null;
  return pricing.free_over_kobo !== null && itemsKobo >= pricing.free_over_kobo ? 0 : fee;
}

export type DeliveryStatus = "preparing" | "with_rider" | "delivered" | "received" | null;

export type DeliveryInfo = {
  delivery_status: DeliveryStatus;
  rider: RiderDetails | null;
  delivery_updated_at: string | null;
  received_at: string | null;
};

/** How each step reads to the owner. A paid order with no step yet is "To send". */
export const deliveryStatus: Record<string, { label: string; tone: "ok" | "attention" | "muted" }> = {
  none: { label: "To send", tone: "attention" },
  preparing: { label: "Getting ready", tone: "muted" },
  with_rider: { label: "With rider", tone: "muted" },
  delivered: { label: "Delivered, not confirmed", tone: "attention" },
  received: { label: "Completed", tone: "ok" },
};

export const deliveryLabel = (s: DeliveryStatus, fulfilment: Fulfilment = null) =>
  fulfilment === "pickup" && s === null
    ? { label: "To collect", tone: "attention" as const }
    : fulfilment === "pickup" && s === "received"
      ? { label: "Collected", tone: "ok" as const }
      : deliveryStatus[s ?? "none"];

/** Google Maps search for an address typed by a customer (the landmark helps in Nigerian addresses). */
export const mapsLink = (address: string, landmark?: string | null) =>
  `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent([address, landmark].filter(Boolean).join(", "))}`;

/** "Motorbike · LAG-123-XY", or "" when neither is known. */
export const vehicleLine = (r: RiderDetails) => [r.vehicle, r.plate_number].filter(Boolean).join(" · ");

/** wa.me link for a Nigerian number typed as "0803 000 0000" or "+234 803…". */
export function whatsappLink(phone: string): string {
  let digits = phone.replace(/\D/g, "");
  if (digits.length === 11 && digits.startsWith("0")) digits = `234${digits.slice(1)}`;
  return `https://wa.me/${digits}`;
}

/** How a rider's availability reads on the Riders page. */
export function riderStatus(r: Rider): { label: string; tone: "ok" | "attention" | "muted" } {
  if (!r.telegram_connected) return { label: "Not on Telegram", tone: "muted" };
  if (r.status === "busy") return { label: "On a delivery", tone: "attention" };
  if (r.status === "available") return { label: "Online", tone: "ok" };
  return { label: "Offline", tone: "muted" };
}

/** Automatic dispatch, as the Orders page shows it (backend: services/dispatch.py). */
export type DispatchInfo = {
  offered_to: string | null;
  offer_expires_at: string | null;
  awaiting_rider_since: string | null;
};
