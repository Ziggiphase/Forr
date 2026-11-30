"use client";

import Link from "next/link";
import { useCallback } from "react";
import { Card, ErrorState, LoadingCards, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { naira, planName, timeAgo } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";

type Stats = {
  users: number;
  businesses: number;
  businesses_by_plan: Record<string, number>;
  conversations_this_month: number;
  tokens_this_month: number;
  payments_this_month: { paid_count: number; paid_kobo: number; failed_count: number };
  recent_signups: { id: string; name: string; email: string; verified: boolean; created_at: string | null }[];
};

// Site Blueprint: Admin overview. Every number links to where it can be checked.
export default function AdminOverviewPage() {
  const [state, reload] = useLoad(useCallback(() => api<Stats>("/admin/stats"), []));

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <PageHeader title="Admin overview" subtitle="This calendar month, across every account." />
      {state.status === "loading" ? (
        <LoadingCards count={6} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Tile href="/admin/users" label="Users" value={state.data.users} />
            <Tile
              href="/admin/businesses"
              label="Businesses"
              value={state.data.businesses}
              note={Object.entries(state.data.businesses_by_plan)
                .map(([tier, n]) => `${n} ${planName(tier)}`)
                .join(" · ")}
            />
            <Tile
              href="/admin/businesses"
              label="Paying businesses"
              value={(state.data.businesses_by_plan.pro ?? 0) + (state.data.businesses_by_plan.premium ?? 0)}
            />
            <Tile href="/admin/businesses" label="Conversations this month" value={state.data.conversations_this_month.toLocaleString()} />
            <Tile href="/admin/businesses" label="AI tokens this month" value={state.data.tokens_this_month.toLocaleString()} />
            <Tile
              href="/admin/payments?status=success"
              label="Customer payments this month"
              value={naira(state.data.payments_this_month.paid_kobo)}
              note={`${state.data.payments_this_month.paid_count} paid · ${state.data.payments_this_month.failed_count} failed`}
            />
          </div>
          <Card>
            <div className="flex items-center justify-between border-b border-line px-5 py-3">
              <h2 className="text-sm font-semibold text-ink">Recent sign-ups</h2>
              <Link href="/admin/users" className="text-sm font-medium text-coral">
                All users
              </Link>
            </div>
            <ul className="divide-y divide-line">
              {state.data.recent_signups.map((u) => (
                <li key={u.id}>
                  <Link href={`/admin/users?q=${encodeURIComponent(u.email)}`} className="flex items-center justify-between gap-3 px-5 py-3 text-sm hover:bg-warm">
                    <span className="min-w-0">
                      <span className="block truncate font-medium text-ink">{u.name}</span>
                      <span className="block truncate text-xs text-slate">{u.email}</span>
                    </span>
                    <span className="shrink-0 text-xs text-slate">
                      {u.verified ? "" : "Not verified · "}
                      {timeAgo(u.created_at)}
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          </Card>
        </>
      )}
    </div>
  );
}

function Tile({ href, label, value, note }: { href: string; label: string; value: React.ReactNode; note?: string }) {
  return (
    <Link href={href} className="block">
      <Card className="h-full p-5 transition-colors hover:border-ink">
        <p className="text-sm text-slate">{label}</p>
        <p className="mt-2 text-3xl font-semibold tracking-tight text-ink">{value}</p>
        {note && <p className="mt-1 text-xs text-slate">{note}</p>}
      </Card>
    </Link>
  );
}
