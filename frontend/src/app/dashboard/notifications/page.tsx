"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";
import { Bell, CheckCheck } from "lucide-react";
import { buttonClass, Card, EmptyState, ErrorState, LoadingCards, PageHeader } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { timeAgo } from "@/lib/format";
import type { Notification } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

// Site Blueprint: Notifications card. Newest first, unread highlighted; clicking one marks it read
// and opens where it points.

export default function NotificationsPage() {
  const router = useRouter();
  const [state, reload] = useLoad(useCallback(() => api<Notification[]>("/notifications"), []));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  // The bell in the top bar refreshes its count on navigation; this nudges it now.
  const changed = () => window.dispatchEvent(new Event("forr:notifications-changed"));

  async function open(n: Notification) {
    if (!n.is_read) {
      await api(`/notifications/${n.id}/read`, { method: "POST" }).catch(() => undefined);
      changed();
    }
    if (n.link) router.push(n.link);
    else reload();
  }

  async function readAll() {
    setBusy(true);
    setError("");
    try {
      await api("/notifications/read-all", { method: "POST" });
      changed();
      reload();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  const unread = state.status === "ready" ? state.data.filter((n) => !n.is_read).length : 0;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <PageHeader
        title="Notifications"
        subtitle={unread ? `${unread} unread` : undefined}
        action={
          unread > 0 ? (
            <button type="button" onClick={readAll} disabled={busy} className={buttonClass.secondary}>
              <CheckCheck className="h-4 w-4" aria-hidden /> {busy ? "Marking…" : "Mark all read"}
            </button>
          ) : undefined
        }
      />
      {error && (
        <p className="rounded-lg bg-error-container px-4 py-3 text-sm text-error" role="alert">
          {error}
        </p>
      )}
      {state.status === "loading" ? (
        <LoadingCards count={2} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <EmptyState icon={<Bell className="h-8 w-8" aria-hidden />} title="You're all caught up" text="We'll let you know here when something needs your attention." />
      ) : (
        <Card>
          <ul className="divide-y divide-line">
            {state.data.map((n) => (
              <li key={n.id}>
                <button type="button" onClick={() => open(n)} className={`flex w-full gap-3 px-5 py-4 text-left hover:bg-warm ${n.is_read ? "" : "bg-coral-tint/40"}`}>
                  <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${n.is_read ? "bg-transparent" : "bg-coral"}`} aria-label={n.is_read ? undefined : "Unread"} />
                  <span className="min-w-0 flex-1">
                    <span className="flex items-baseline justify-between gap-3">
                      <span className={`text-sm ${n.is_read ? "text-ink" : "font-semibold text-ink"}`}>{n.title}</span>
                      <span className="shrink-0 text-xs text-slate">{timeAgo(n.created_at)}</span>
                    </span>
                    <span className="mt-0.5 block text-sm text-slate">{n.message}</span>
                    {n.link && <span className="mt-1 block text-xs font-medium text-coral">Open</span>}
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
