"use client";

import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useState } from "react";
import { Badge, buttonClass, Card, ErrorState, inputClass, LoadingCards, PageHeader } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { naira, paymentStatus } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";

type Row = {
  id: string;
  type: string;
  business: string;
  amount_kobo: number;
  status: string;
  paystack_reference: string;
  started_checkout: boolean;
  created_at: string | null;
  paid_at: string | null;
};

const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-NG", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "";

export default function AdminPaymentsPage() {
  return (
    <Suspense>
      <Payments />
    </Suspense>
  );
}

function Payments() {
  const [status, setStatus] = useState(useSearchParams().get("status") ?? "");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [notice, setNotice] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const load = useCallback(() => {
    const params = new URLSearchParams();
    if (status) params.set("status", status);
    if (from) params.set("from", from);
    if (to) params.set("to", to);
    const qs = params.toString();
    return api<Row[]>(`/admin/payments${qs ? `?${qs}` : ""}`);
  }, [status, from, to]);
  const [state, reload] = useLoad(load);

  async function recheck(p: Row) {
    setBusy(p.id);
    setNotice(null);
    try {
      const res = await api<{ status: string; paystack_status: string }>(`/admin/payments/${p.id}/recheck`, { method: "POST" });
      setNotice({
        ok: true,
        text: res.status === "success" ? `${p.paystack_reference}: Paystack confirms it was paid. Marked paid.` : `${p.paystack_reference}: Paystack says "${res.paystack_status}". Left as it is.`,
      });
      reload();
    } catch (err) {
      setNotice({ ok: false, text: errorText(err) });
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      <PageHeader title="Payments" subtitle="Customer checkout payments across all businesses. Plan payments aren't recorded here yet." />
      <div className="flex flex-wrap items-end gap-3">
        <label className="text-sm font-medium text-ink">
          Status
          <select value={status} onChange={(e) => setStatus(e.target.value)} className={inputClass}>
            <option value="">All</option>
            <option value="success">Paid</option>
            <option value="pending">Pending</option>
            <option value="failed">Failed</option>
          </select>
        </label>
        <label className="text-sm font-medium text-ink">
          From
          <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} className={inputClass} />
        </label>
        <label className="text-sm font-medium text-ink">
          To
          <input type="date" value={to} onChange={(e) => setTo(e.target.value)} className={inputClass} />
        </label>
      </div>
      {notice && (
        <p className={`rounded-lg px-4 py-3 text-sm ${notice.ok ? "bg-sky-tint text-ink" : "bg-error-container text-error"}`} role={notice.ok ? "status" : "alert"}>
          {notice.text}
        </p>
      )}
      {state.status === "loading" ? (
        <LoadingCards count={3} />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : state.data.length === 0 ? (
        <p className="text-sm text-slate">No payments match.</p>
      ) : (
        <Card className="overflow-x-auto">
          <table className="w-full min-w-[52rem] text-left text-sm">
            <thead className="text-xs text-slate">
              <tr className="border-b border-line">
                <th className="px-4 py-3 font-medium">Date</th>
                <th className="px-4 py-3 font-medium">Business</th>
                <th className="px-4 py-3 font-medium">Type</th>
                <th className="px-4 py-3 font-medium">Amount</th>
                <th className="px-4 py-3 font-medium">Status</th>
                <th className="px-4 py-3 font-medium">Paystack reference</th>
                <th className="px-4 py-3">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {state.data.map((p) => {
                const s = paymentStatus[p.status] ?? { label: p.status === "expired" ? "Expired" : p.status, tone: "muted" as const };
                return (
                  <tr key={p.id}>
                    <td className="whitespace-nowrap px-4 py-3 text-slate">{when(p.created_at)}</td>
                    <td className="px-4 py-3 text-ink">{p.business}</td>
                    <td className="px-4 py-3 text-slate">{p.type}</td>
                    <td className="px-4 py-3 font-medium text-ink">{naira(p.amount_kobo)}</td>
                    <td className="px-4 py-3">
                      <Badge tone={s.tone}>{s.label}</Badge>
                    </td>
                    <td className="break-all px-4 py-3 font-mono text-xs text-slate">{p.paystack_reference}</td>
                    <td className="px-4 py-3 text-right">
                      {p.status === "pending" && p.started_checkout && (
                        <button type="button" onClick={() => recheck(p)} disabled={busy !== null} className={buttonClass.secondary}>
                          {busy === p.id ? "Checking…" : "Re-check with Paystack"}
                        </button>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
