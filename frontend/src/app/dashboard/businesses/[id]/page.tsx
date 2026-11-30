"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback } from "react";
import { AlertTriangle, ArrowRight, Bot, ChartColumn, Inbox, MessageSquareDot, Plug, ShoppingBag } from "lucide-react";
import { Badge, Card, ErrorState, NotFoundState, Skeleton } from "@/components/app/ui";
import { api } from "@/lib/api";
import { channelLabel, conversationStatus, naira, paymentStatus, percent, planName, timeAgo } from "@/lib/format";
import { businessPath } from "@/lib/site";
import type { Overview } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

export default function OverviewPage() {
  const { id } = useParams<{ id: string }>();
  const load = useCallback(() => api<Overview>(`/businesses/${id}/overview`), [id]);
  const [state, reload] = useLoad(load);

  if (state.status === "loading") return <OverviewSkeleton />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;

  const o = state.data;
  const path = (segment = "") => businessPath(id, segment);
  const noChannel = !o.business.is_telegram_connected && !o.business.is_whatsapp_connected;

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-ink">{o.business.name}</h1>
        <Badge tone={o.business.agent_enabled ? "ok" : "muted"}>AI agent {o.business.agent_enabled ? "on" : "off"}</Badge>
        <Badge>{planName(o.plan.tier)} plan</Badge>
      </div>

      {/* Each banner shows only when it is true (Site Blueprint: Overview card). */}
      <div className="space-y-3">
        {o.plan.limit_reached && (
          <Banner href={path("billing")} action="Upgrade plan" icon={<AlertTriangle className="h-5 w-5" aria-hidden />} urgent>
            You&apos;ve used all {o.plan.limit} conversations this month. The agent is paused for new customers.
          </Banner>
        )}
        {!o.business.agent_enabled && (
          <Banner href={path("agent")} action="Turn on" icon={<Bot className="h-5 w-5" aria-hidden />}>
            Your AI agent is off. New messages wait for you in the Inbox.
          </Banner>
        )}
        {noChannel && (
          <Banner href={path("channels")} action="Connect WhatsApp" icon={<Plug className="h-5 w-5" aria-hidden />}>
            No channel connected yet, so customers can&apos;t reach your agent.
          </Banner>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat href={path("inbox")} icon={<MessageSquareDot className="h-5 w-5" aria-hidden />} label="Conversations this month" value={o.stats.conversations} />
        <Stat
          href={path("inbox")}
          icon={<Inbox className="h-5 w-5" aria-hidden />}
          label="Unread"
          value={o.stats.unread}
          note={o.stats.needs_you ? `${o.stats.needs_you} need you` : undefined}
          highlight={o.stats.unread > 0}
        />
        <Stat
          href={path("orders")}
          icon={<ShoppingBag className="h-5 w-5" aria-hidden />}
          label="Orders paid this month"
          value={o.stats.orders_paid}
          note={o.stats.orders_paid ? naira(o.stats.revenue_kobo) : undefined}
        />
        <Stat href={path("analytics")} icon={<ChartColumn className="h-5 w-5" aria-hidden />} label="Escalation rate" value={percent(o.stats.escalation_rate)} note="Chats handed to you" />
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Panel title="Recent conversations" href={path("inbox")} linkText="Open Inbox">
          {o.recent_conversations.length === 0 ? (
            <Empty>
              {noChannel ? (
                <>
                  Connect a channel and conversations will show up here.{" "}
                  <Link href={path("channels")} className="font-medium text-coral">Connect now</Link>
                </>
              ) : (
                "When customers message you, their conversations show up here."
              )}
            </Empty>
          ) : (
            <ul className="divide-y divide-line">
              {o.recent_conversations.map((c) => {
                const status = conversationStatus[c.status] ?? { label: c.status, tone: "muted" as const };
                return (
                  <li key={c.id}>
                    <Link href={`${path("inbox")}?conversation=${c.id}`} className="flex items-center gap-3 px-5 py-3 hover:bg-warm">
                      <span className={`h-2 w-2 shrink-0 rounded-full ${c.is_unread ? "bg-coral" : "bg-transparent"}`} aria-label={c.is_unread ? "Unread" : undefined} />
                      <span className="min-w-0 flex-1">
                        <span className={`block truncate text-sm ${c.is_unread ? "font-semibold text-ink" : "text-ink"}`}>{c.customer}</span>
                        <span className="block text-xs text-slate">
                          {channelLabel(c.channel)} · {timeAgo(c.last_activity_at)}
                        </span>
                      </span>
                      <Badge tone={status.tone}>{status.label}</Badge>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>

        <Panel title="Recent orders" href={path("orders")} linkText="All orders">
          {o.recent_orders.length === 0 ? (
            <Empty>When the agent sends a checkout link, the order shows up here.</Empty>
          ) : (
            <ul className="divide-y divide-line">
              {o.recent_orders.map((order) => {
                const status = paymentStatus[order.status] ?? { label: order.status, tone: "muted" as const };
                return (
                  <li key={order.id} className="flex items-center gap-3 px-5 py-3">
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-semibold text-ink">{naira(order.amount_kobo)}</span>
                      <span className="block truncate text-xs text-slate">
                        {order.customer ?? "Customer"} · {timeAgo(order.created_at)}
                      </span>
                    </span>
                    <Badge tone={status.tone}>{status.label}</Badge>
                    {order.conversation_id && (
                      <Link href={`${path("inbox")}?conversation=${order.conversation_id}`} className="text-xs font-medium text-coral hover:text-coral-hover">
                        Open chat
                      </Link>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>
      </div>

      <Link href={path("billing")} className="block">
        <Card className="p-5 transition-colors hover:border-ink">
          <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
            <span className="font-semibold text-ink">
              {planName(o.plan.tier)} plan: {o.plan.usage} of {o.plan.limit} conversations used this month
            </span>
            <span className="inline-flex items-center gap-1 font-medium text-coral">
              Billing <ArrowRight className="h-4 w-4" aria-hidden />
            </span>
          </div>
          <div
            className="mt-3 h-2 overflow-hidden rounded-full bg-mist"
            role="progressbar"
            aria-valuemin={0}
            aria-valuemax={o.plan.limit}
            aria-valuenow={o.plan.usage}
            aria-label="Conversations used this month"
          >
            <div
              className={`h-full rounded-full ${o.plan.limit_reached ? "bg-coral" : "bg-ink"}`}
              style={{ width: `${Math.min(100, (o.plan.usage / Math.max(1, o.plan.limit)) * 100)}%` }}
            />
          </div>
        </Card>
      </Link>
    </div>
  );
}

function Banner({ href, action, icon, urgent, children }: { href: string; action: string; icon: React.ReactNode; urgent?: boolean; children: React.ReactNode }) {
  return (
    <div className={`flex flex-wrap items-center gap-3 rounded-xl border px-4 py-3 ${urgent ? "border-coral bg-coral-tint" : "border-line bg-warm"}`} role="status">
      <span className="text-coral-hover">{icon}</span>
      <p className="min-w-0 flex-1 text-sm text-ink">{children}</p>
      <Link href={href} className="rounded-lg bg-ink px-3 py-1.5 text-sm font-semibold text-white hover:bg-ink/90">
        {action}
      </Link>
    </div>
  );
}

function Stat({ href, icon, label, value, note, highlight }: { href: string; icon: React.ReactNode; label: string; value: React.ReactNode; note?: string; highlight?: boolean }) {
  return (
    <Link href={href} className="block">
      <Card className="h-full p-5 transition-colors hover:border-ink">
        <span className="flex items-center gap-2 text-sm text-slate">
          <span className={highlight ? "text-coral" : "text-slate"}>{icon}</span>
          {label}
        </span>
        <span className="mt-3 block text-3xl font-semibold tracking-tight text-ink">{value}</span>
        {note && <span className="mt-1 block text-xs text-slate">{note}</span>}
      </Card>
    </Link>
  );
}

function Panel({ title, href, linkText, children }: { title: string; href: string; linkText: string; children: React.ReactNode }) {
  return (
    <Card className="overflow-hidden">
      <div className="flex items-center justify-between border-b border-line px-5 py-3">
        <h2 className="text-sm font-semibold text-ink">{title}</h2>
        <Link href={href} className="text-sm font-medium text-coral hover:text-coral-hover">
          {linkText}
        </Link>
      </div>
      {children}
    </Card>
  );
}

function Empty({ children }: { children: React.ReactNode }) {
  return <p className="px-5 py-8 text-center text-sm text-slate">{children}</p>;
}

function OverviewSkeleton() {
  return (
    <div className="mx-auto w-full max-w-6xl space-y-6" role="status" aria-label="Loading">
      <Skeleton className="h-8 w-64" />
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {Array.from({ length: 4 }, (_, i) => (
          <Skeleton key={i} className="h-28" />
        ))}
      </div>
      <div className="grid gap-6 lg:grid-cols-2">
        <Skeleton className="h-64" />
        <Skeleton className="h-64" />
      </div>
    </div>
  );
}
