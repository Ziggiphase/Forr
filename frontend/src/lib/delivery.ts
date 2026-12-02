// Delivery after payment (backend: services/delivery.py).

export type Rider = { id: string; name: string; phone: string; vehicle: string | null; plate_number: string | null };
export type RiderDetails = Omit<Rider, "id">;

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

export const deliveryLabel = (s: DeliveryStatus) => deliveryStatus[s ?? "none"];

/** "Motorbike · LAG-123-XY", or "" when neither is known. */
export const vehicleLine = (r: RiderDetails) => [r.vehicle, r.plate_number].filter(Boolean).join(" · ");
