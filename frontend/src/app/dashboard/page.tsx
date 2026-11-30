"use client";

import Link from "next/link";
import { Bot, Building2, MessageCircle, Plus, Send } from "lucide-react";
import { Badge, buttonClass, Card, EmptyState, ErrorState, LoadingCards, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";
import { planName } from "@/lib/format";
import { businessPath } from "@/lib/site";
import type { Business, Overview } from "@/lib/types";

type Row = { business: Business; overview: Overview | null };

async function loadRows(): Promise<Row[]> {
  const businesses = await api<Business[]>("/businesses");
  // One summary per business, fetched together. A card still shows if its summary fails.
  const overviews = await Promise.all(businesses.map((b) => api<Overview>(`/businesses/${b.id}/overview`).catch(() => null)));
  return businesses.map((business, i) => ({ business, overview: overviews[i] }));
}

export default function BusinessesPage() {
  const [state, reload] = useLoad(loadRows);
  const rows = state.status === "ready" ? state.data : null;

  const addButton = (
    <Link href="/dashboard/businesses/new" className={buttonClass.primary}>
      <Plus className="h-4 w-4" aria-hidden /> Add business
    </Link>
  );

  return (
    <div className="space-y-6">
      <PageHeader title="Your businesses" subtitle="Pick a business to see its inbox, products and agent." action={rows?.length ? addButton : undefined} />
      {state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : rows === null ? (
        <LoadingCards />
      ) : rows.length === 0 ? (
        <EmptyState
          icon={<Building2 className="h-8 w-8" aria-hidden />}
          title="No businesses yet"
          text="Add your first business to set up its AI agent, connect WhatsApp or Telegram, and add products."
          action={addButton}
        />
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {rows.map(({ business, overview }) => (
            <BusinessCard key={business.id} business={business} overview={overview} />
          ))}
        </div>
      )}
    </div>
  );
}

function BusinessCard({ business, overview }: Row) {
  const channels = [business.is_whatsapp_connected && "WhatsApp", business.is_telegram_connected && "Telegram"].filter(Boolean) as string[];
  const unread = overview?.stats.unread ?? 0;
  return (
    <Link href={businessPath(business.id)} className="group block">
      <Card className="h-full p-5 transition-colors group-hover:border-ink">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="truncate text-lg font-semibold text-ink">{business.name}</h2>
            <p className="truncate text-sm text-slate">{business.business_type}</p>
          </div>
          {overview && <Badge>{planName(overview.plan.tier)}</Badge>}
        </div>
        <dl className="mt-5 space-y-2 text-sm">
          <div className="flex items-center gap-2">
            <dt className="sr-only">Channels</dt>
            {business.is_whatsapp_connected ? <MessageCircle className="h-4 w-4 text-coral" aria-hidden /> : <Send className="h-4 w-4 text-slate" aria-hidden />}
            <dd className={channels.length ? "text-ink" : "text-slate"}>{channels.length ? channels.join(" and ") : "No channel connected"}</dd>
          </div>
          <div className="flex items-center gap-2">
            <dt className="sr-only">AI agent</dt>
            <Bot className={`h-4 w-4 ${business.agent_enabled ? "text-coral" : "text-slate"}`} aria-hidden />
            <dd className={business.agent_enabled ? "text-ink" : "text-slate"}>AI agent {business.agent_enabled ? "on" : "off"}</dd>
          </div>
        </dl>
        <p className="mt-5 border-t border-line pt-4 text-sm">
          {unread > 0 ? (
            <span className="font-semibold text-coral-hover">
              {unread} unread conversation{unread === 1 ? "" : "s"}
            </span>
          ) : (
            <span className="text-slate">No unread conversations</span>
          )}
        </p>
      </Card>
    </Link>
  );
}
