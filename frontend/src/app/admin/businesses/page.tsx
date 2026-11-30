"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import ReasonDialog from "@/components/admin/ReasonDialog";
import Dialog from "@/components/app/Dialog";
import { Badge, Card, ErrorState, LoadingCards, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { planName } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";

type Row = {
  id: string;
  name: string;
  owner_email: string;
  plan: string;
  channels: string[];
  agent_enabled: boolean;
  conversations_this_month: number;
  limit: number;
  tokens_used: number;
};
type Detail = {
  id: string;
  name: string;
  business_type: string;
  address: string;
  created_at: string | null;
  owner: { name: string; email: string; status: string } | null;
  plan: string;
  limit: number;
  conversations_this_month: number;
  conversations_total: number;
  products: number;
  orders_paid: number;
  channels: { whatsapp: boolean; telegram: boolean };
  payout_connected: boolean;
  agent_enabled: boolean;
  tokens_used: number;
};

export default function AdminBusinessesPage() {
  return (
    <Suspense>
      <Businesses />
    </Suspense>
  );
}

function Businesses() {
  const [query, setQuery] = useState("");
  const [search, setSearch] = useState("");
  const [openId, setOpenId] = useState<string | null>(useSearchParams().get("open"));
  const [state, reload] = useLoad(useCallback(() => api<Row[]>(`/admin/businesses${search ? `?q=${encodeURIComponent(search)}` : ""}`), [search]));

  useEffect(() => {
    const t = setTimeout(() => setSearch(query.trim()), 300);
    return () => clearTimeout(t);
  }, [query]);

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <PageHeader title="Businesses" subtitle="Plans, usage and channels. Message contents are never shown here." />
      <label className="relative block max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate" aria-hidden />
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by business or owner email"
          aria-label="Search businesses"
          className="w-full rounded-lg border-line bg-white py-2 pl-9 text-sm focus:border-coral focus:ring-coral"
        />
      </label>
      {state.status === "loading" ? (
        <LoadingCards count={3} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <p className="text-sm text-slate">No businesses match.</p>
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[52rem] text-left text-sm">
            <thead className="text-xs text-slate">
              <tr className="border-b border-line">
                <th className="px-4 py-3 font-medium">Business</th>
                <th className="px-4 py-3 font-medium">Owner</th>
                <th className="px-4 py-3 font-medium">Plan</th>
                <th className="px-4 py-3 font-medium">Channels</th>
                <th className="px-4 py-3 font-medium">Agent</th>
                <th className="px-4 py-3 font-medium">This month</th>
                <th className="px-4 py-3 font-medium">Tokens</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {state.data.map((b) => (
                <tr key={b.id} onClick={() => setOpenId(b.id)} className="cursor-pointer hover:bg-warm/60">
                  <td className="px-4 py-3">
                    <button type="button" onClick={() => setOpenId(b.id)} className="font-medium text-ink hover:underline">
                      {b.name}
                    </button>
                  </td>
                  <td className="px-4 py-3 text-slate">{b.owner_email}</td>
                  <td className="px-4 py-3 text-ink">{planName(b.plan)}</td>
                  <td className="px-4 py-3 text-slate">{b.channels.join(", ") || "None"}</td>
                  <td className="px-4 py-3">{b.agent_enabled ? <Badge tone="ok">On</Badge> : <Badge>Off</Badge>}</td>
                  <td className={`px-4 py-3 ${b.conversations_this_month >= b.limit ? "font-semibold text-coral-hover" : "text-ink"}`}>
                    {b.conversations_this_month} / {b.limit}
                  </td>
                  <td className="px-4 py-3 text-slate">{b.tokens_used.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {openId && <BusinessPanel id={openId} onClose={() => setOpenId(null)} onChanged={reload} />}
    </div>
  );
}

function BusinessPanel({ id, onClose, onChanged }: { id: string; onClose: () => void; onChanged: () => void }) {
  const [state, reload] = useLoad(useCallback(() => api<Detail>(`/admin/businesses/${id}`), [id]));
  const [confirm, setConfirm] = useState(false);
  const b = state.status === "ready" ? state.data : null;
  const rows: [string, React.ReactNode][] = b
    ? [
        ["Owner", b.owner ? `${b.owner.name} · ${b.owner.email}${b.owner.status === "suspended" ? " (suspended)" : ""}` : "—"],
        ["Type", b.business_type],
        ["Address", b.address],
        ["Plan", `${planName(b.plan)} · ${b.conversations_this_month} of ${b.limit} conversations this month`],
        ["Conversations ever", b.conversations_total],
        ["Products", b.products],
        ["Paid orders", b.orders_paid],
        ["Channels", [b.channels.whatsapp && "WhatsApp", b.channels.telegram && "Telegram"].filter(Boolean).join(", ") || "None"],
        ["Payout account", b.payout_connected ? "Added" : "Not added"],
        ["AI tokens used", b.tokens_used.toLocaleString()],
      ]
    : [];

  return (
    <>
      <Dialog open onClose={onClose} title={b?.name ?? "Business"} side>
        {state.status === "loading" ? (
          <p className="text-sm text-slate">Loading…</p>
        ) : state.status === "error" ? (
          <p className="text-sm text-error">{state.message}</p>
        ) : (
          b && (
            <div className="space-y-5 text-sm">
              <dl className="divide-y divide-line rounded-lg border border-line">
                {rows.map(([k, v]) => (
                  <div key={k} className="grid grid-cols-3 gap-3 px-3 py-2">
                    <dt className="text-slate">{k}</dt>
                    <dd className="col-span-2 text-ink">{v}</dd>
                  </div>
                ))}
              </dl>
              <div className="rounded-lg border border-line p-4">
                <p className="font-semibold text-ink">AI agent is {b.agent_enabled ? "on" : "off"}</p>
                <p className="mt-1 text-slate">Turn it off in an emergency, for example abuse. The owner can turn it back on.</p>
                {b.agent_enabled && (
                  <button type="button" onClick={() => setConfirm(true)} className="mt-3 rounded-lg border border-error px-4 py-2 font-semibold text-error hover:bg-error-container">
                    Turn agent off
                  </button>
                )}
              </div>
            </div>
          )
        )}
      </Dialog>
      {b && (
        <ReasonDialog
          open={confirm}
          onClose={() => setConfirm(false)}
          title={`Turn off the agent for ${b.name}?`}
          description="New messages will wait for the owner in their Inbox instead of being answered by the AI."
          confirmLabel="Turn off"
          onConfirm={async (reason) => {
            await api(`/admin/businesses/${b.id}/agent-off`, { method: "POST", json: { reason } });
            reload();
            onChanged();
          }}
        />
      )}
    </>
  );
}
