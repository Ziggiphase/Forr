// Display helpers shared by the app pages.

/** Whole kobo -> "₦8,500", or "₦8,500.50" when there are kobo (the same figure the agent quotes). */
export const naira = (kobo: number) => {
  const whole = kobo % 100 === 0;
  return new Intl.NumberFormat("en-NG", {
    style: "currency",
    currency: "NGN",
    minimumFractionDigits: whole ? 0 : 2,
    maximumFractionDigits: whole ? 0 : 2,
  }).format(kobo / 100);
};

export const percent = (ratio: number) => `${Math.round(ratio * 100)}%`;

export function timeAgo(iso: string | null | undefined): string {
  if (!iso) return "";
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days} d ago`;
  return new Date(iso).toLocaleDateString("en-NG", { day: "numeric", month: "short" });
}

export const channelLabel = (channel: string) => ({ whatsapp: "WhatsApp", telegram: "Telegram" })[channel] ?? channel;

// Conversation statuses used by the backend (services/inbox.py).
export const conversationStatus: Record<string, { label: string; tone: "ok" | "attention" | "muted" }> = {
  ai_handling: { label: "AI handling", tone: "ok" },
  needs_human: { label: "Needs you", tone: "attention" },
  manual: { label: "You're replying", tone: "muted" },
  resolved_pending_feedback: { label: "Awaiting feedback", tone: "muted" },
  resolved: { label: "Resolved", tone: "muted" },
  limit_reached: { label: "Paused: limit reached", tone: "attention" },
};

export const paymentStatus: Record<string, { label: string; tone: "ok" | "attention" | "muted" }> = {
  success: { label: "Paid", tone: "ok" },
  pending: { label: "Pending", tone: "muted" },
  failed: { label: "Failed", tone: "attention" },
};

export const planName = (tier: string) => ({ free: "Free", pro: "Pro", premium: "Premium" })[tier] ?? tier;
