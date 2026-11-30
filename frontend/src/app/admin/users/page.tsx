"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import ReasonDialog from "@/components/admin/ReasonDialog";
import Dialog from "@/components/app/Dialog";
import { Badge, buttonClass, Card, ErrorState, LoadingCards, PageHeader } from "@/components/app/ui";
import { api } from "@/lib/api";
import { planName } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";

type UserRow = { id: string; name: string; email: string; verified: boolean; role: string; status: string; created_at: string | null; businesses: number };
type UserDetail = UserRow & { business_list: { id: string; name: string; plan: string; agent_enabled: boolean }[] };

const day = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString("en-NG", { day: "numeric", month: "short", year: "numeric" }) : "");

export default function AdminUsersPage() {
  return (
    <Suspense>
      <Users />
    </Suspense>
  );
}

function Users() {
  const initial = useSearchParams().get("q") ?? "";
  const [query, setQuery] = useState(initial);
  const [search, setSearch] = useState(initial);
  const [state, reload] = useLoad(useCallback(() => api<UserRow[]>(`/admin/users${search ? `?q=${encodeURIComponent(search)}` : ""}`), [search]));
  const [openId, setOpenId] = useState<string | null>(null);

  // Search as you type, after a short pause.
  useEffect(() => {
    const t = setTimeout(() => setSearch(query.trim()), 300);
    return () => clearTimeout(t);
  }, [query]);

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <PageHeader title="Users" subtitle="Every account. Suspending one stops it logging in." />
      <label className="relative block max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate" aria-hidden />
        <input
          type="search"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search by name or email"
          aria-label="Search users"
          className="w-full rounded-lg border-line bg-white py-2 pl-9 text-sm focus:border-coral focus:ring-coral"
        />
      </label>
      {state.status === "loading" ? (
        <LoadingCards count={3} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <p className="text-sm text-slate">No users match.</p>
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[44rem] text-left text-sm">
            <thead className="text-xs text-slate">
              <tr className="border-b border-line">
                <th className="px-4 py-3 font-medium">Name</th>
                <th className="px-4 py-3 font-medium">Email</th>
                <th className="px-4 py-3 font-medium">Verified</th>
                <th className="px-4 py-3 font-medium">Signed up</th>
                <th className="px-4 py-3 font-medium">Businesses</th>
                <th className="px-4 py-3 font-medium">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {state.data.map((u) => (
                <tr key={u.id} onClick={() => setOpenId(u.id)} className="cursor-pointer hover:bg-warm/60">
                  <td className="px-4 py-3">
                    <button type="button" onClick={() => setOpenId(u.id)} className="font-medium text-ink hover:underline">
                      {u.name}
                    </button>
                    {u.role === "admin" && <span className="ml-2"><Badge>Admin</Badge></span>}
                  </td>
                  <td className="px-4 py-3 text-slate">{u.email}</td>
                  <td className="px-4 py-3 text-slate">{u.verified ? "Yes" : "No"}</td>
                  <td className="px-4 py-3 text-slate">{day(u.created_at)}</td>
                  <td className="px-4 py-3 text-ink">{u.businesses}</td>
                  <td className="px-4 py-3">{u.status === "suspended" ? <Badge tone="attention">Suspended</Badge> : <Badge tone="ok">Active</Badge>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {openId && <UserPanel id={openId} onClose={() => setOpenId(null)} onChanged={reload} />}
    </div>
  );
}

function UserPanel({ id, onClose, onChanged }: { id: string; onClose: () => void; onChanged: () => void }) {
  const [state, reload] = useLoad(useCallback(() => api<UserDetail>(`/admin/users/${id}`), [id]));
  const [confirm, setConfirm] = useState(false);
  const u = state.status === "ready" ? state.data : null;
  const suspended = u?.status === "suspended";

  return (
    <>
      <Dialog open onClose={onClose} title="User" side>
        {state.status === "loading" ? (
          <p className="text-sm text-slate">Loading…</p>
        ) : state.status === "error" ? (
          <p className="text-sm text-error">{state.message}</p>
        ) : (
          u && (
            <div className="space-y-5 text-sm">
              <div>
                <p className="text-lg font-semibold text-ink">{u.name}</p>
                <p className="text-slate">{u.email}</p>
                <p className="mt-1 text-xs text-slate">
                  Signed up {day(u.created_at)} · {u.verified ? "Email verified" : "Email not verified"} · {u.role}
                </p>
              </div>
              <div>
                <p className="text-xs font-semibold uppercase tracking-wide text-slate">Businesses</p>
                {u.business_list.length === 0 ? (
                  <p className="mt-2 text-slate">None yet.</p>
                ) : (
                  <ul className="mt-2 divide-y divide-line rounded-lg border border-line">
                    {u.business_list.map((b) => (
                      <li key={b.id}>
                        <Link href={`/admin/businesses?open=${b.id}`} className="flex justify-between gap-3 px-3 py-2 hover:bg-warm">
                          <span className="font-medium text-ink">{b.name}</span>
                          <span className="text-slate">
                            {planName(b.plan)} · agent {b.agent_enabled ? "on" : "off"}
                          </span>
                        </Link>
                      </li>
                    ))}
                  </ul>
                )}
              </div>
              {u.role !== "admin" && (
                <button type="button" onClick={() => setConfirm(true)} className={suspended ? buttonClass.primary : "rounded-lg border border-error px-4 py-2 font-semibold text-error hover:bg-error-container"}>
                  {suspended ? "Unsuspend account" : "Suspend account"}
                </button>
              )}
            </div>
          )
        )}
      </Dialog>
      {u && (
        <ReasonDialog
          open={confirm}
          onClose={() => setConfirm(false)}
          title={suspended ? `Unsuspend ${u.name}?` : `Suspend ${u.name}?`}
          description={
            suspended
              ? "They'll be able to log in again. Their agents stay as they are."
              : "They won't be able to log in or use Forr until unsuspended. Their agents keep answering customers unless you turn them off too."
          }
          confirmLabel={suspended ? "Unsuspend" : "Suspend"}
          danger={!suspended}
          onConfirm={async (reason) => {
            await api(`/admin/users/${u.id}/${suspended ? "unsuspend" : "suspend"}`, { method: "POST", json: { reason } });
            reload();
            onChanged();
          }}
        />
      )}
    </>
  );
}
