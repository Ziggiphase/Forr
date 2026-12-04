// Shapes returned by the backend API.

import type { DeliveryPricing } from "@/lib/delivery";

export type Business = {
  id: string;
  name: string;
  business_type: string;
  description?: string | null;
  address: string;
  size: string;
  service_mode: string;
  agent_enabled: boolean;
  is_telegram_connected: boolean;
  is_whatsapp_connected: boolean;
  /** Delivery fees by area; null when none are set. */
  delivery_pricing: DeliveryPricing | null;
};

export type Overview = {
  business: Pick<Business, "id" | "name" | "business_type" | "agent_enabled" | "is_telegram_connected" | "is_whatsapp_connected">;
  plan: { tier: string; usage: number; limit: number; limit_reached: boolean; period_start: string };
  stats: { conversations: number; unread: number; needs_you: number; orders_paid: number; revenue_kobo: number; escalation_rate: number };
  recent_conversations: { id: string; customer: string; channel: string; status: string; is_unread: boolean; last_activity_at: string | null }[];
  recent_orders: {
    id: string;
    reference: string;
    amount_kobo: number;
    currency: string;
    status: string;
    customer: string | null;
    conversation_id: string | null;
    created_at: string | null;
  }[];
};

export type Notification = { id: string; title: string; message: string; is_read: boolean; created_at: string; link: string | null };
