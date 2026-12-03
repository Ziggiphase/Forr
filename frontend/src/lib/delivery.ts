// Delivery after payment (backend: services/delivery.py).

export type Rider = { id: string; name: string; phone: string; vehicle: string | null; plate_number: string | null; photo_id: string | null };
/** The rider as the customer was told, saved on the order. */
export type RiderDetails = Omit<Rider, "id" | "photo_id">;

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
};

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
