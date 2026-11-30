"use client";

import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { Check } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import { Badge, buttonClass, Card, ErrorState, NotFoundState, PageHeader, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { planName } from "@/lib/format";
import { plans } from "@/lib/site";
import { useLoad } from "@/lib/useLoad";

type Status = { tier: string; status: string; limit: number; usage: number; period_start: string; period_end: string | null };
type Return = "checking" | "done" | "not-yet" | null;

const date = (iso: string) => new Date(iso).toLocaleDateString("en-NG", { day: "numeric", month: "long", year: "numeric" });
const RANK: Record<string, number> = { free: 0, pro: 1, premium: 2 };

export default function BillingPage() {
  return (
    <Suspense>
      <Billing />
    </Suspense>
  );
}

function Billing() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const wanted = useSearchParams().get("upgrade");
  const [state, reload] = useLoad(useCallback(() => api<Status>(`/businesses/${id}/billing/status`), [id]));
  const [returning, setReturning] = useState<Return>(wanted ? "checking" : null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState("");
  const [confirmFree, setConfirmFree] = useState(false);

  // Back from Paystack (?upgrade=pro): the plan changes only when Paystack's webhook confirms
  // the payment, so check a few times before saying anything (Site Blueprint: Billing card).
  useEffect(() => {
    if (!wanted) return;
    let tries = 0;
    let stopped = false;
    const check = async () => {
      if (stopped) return;
      try {
        const s = await api<Status>(`/businesses/${id}/billing/status`);
        if (s.tier === wanted) {
          setReturning("done");
          reload();
          return;
        }
      } catch {
        // keep trying
      }
      if (++tries >= 10) setReturning("not-yet");
      else setTimeout(check, 3000);
    };
    check();
    return () => {
      stopped = true;
    };
  }, [wanted, id, reload]);

  async function choose(tier: string) {
    setBusy(tier);
    setError("");
    try {
      const res = await api<{ authorization_url?: string }>(`/businesses/${id}/billing/upgrade`, { method: "POST", json: { plan: tier } });
      if (res.authorization_url) {
        window.location.assign(res.authorization_url); // Paystack's secure payment page (another site)
        return;
      }
      setConfirmFree(false);
      reload();
    } catch (err) {
      setError(errorText(err));
    }
    setBusy(null);
  }

  if (state.status === "loading") return <Skeleton className="mx-auto h-96 w-full max-w-5xl" />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;
  const s = state.data;
  const usedShare = Math.min(100, (s.usage / Math.max(1, s.limit)) * 100);

  return (
    <div className="mx-auto w-full max-w-5xl space-y-6">
      <PageHeader title="Billing" subtitle="This business's plan. Each business you run has its own." />

      {returning === "checking" && (
        <p className="rounded-xl border border-line bg-warm px-4 py-3 text-sm text-ink" role="status">
          Confirming your payment with Paystack…
        </p>
      )}
      {returning === "done" && (
        <p className="rounded-xl border border-line bg-sky-tint px-4 py-3 text-sm text-ink" role="status">
          Plan upgraded to {planName(wanted ?? "")}. Thank you!{" "}
          <button type="button" onClick={() => router.replace("?")} className="font-medium underline">
            Dismiss
          </button>
        </p>
      )}
      {returning === "not-yet" && (
        <p className="rounded-xl border border-coral bg-coral-tint px-4 py-3 text-sm text-ink" role="alert">
          We haven&apos;t had confirmation from Paystack yet. If you paid, your plan updates within a few minutes; if you cancelled, nothing was charged.
        </p>
      )}

      <Card className="p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-3">
          <div>
            <p className="text-sm text-slate">Current plan</p>
            <p className="text-2xl font-semibold text-ink">{planName(s.tier)}</p>
          </div>
          <p className="text-sm text-slate">
            {s.period_end && s.tier !== "free" ? `Paid until ${date(s.period_end)}. Renew by upgrading again; automatic renewal is coming.` : "Free plan: no payment needed."}
          </p>
        </div>
        <div className="mt-5">
          <div className="flex justify-between text-sm">
            <span className="text-ink">
              {s.usage} of {s.limit} conversations used this month
            </span>
            <span className="text-slate">since {date(s.period_start)}</span>
          </div>
          <div className="mt-2 h-2 overflow-hidden rounded-full bg-mist" role="progressbar" aria-valuemin={0} aria-valuemax={s.limit} aria-valuenow={s.usage} aria-label="Conversations used">
            <div className={`h-full rounded-full ${usedShare >= 100 ? "bg-coral" : "bg-ink"}`} style={{ width: `${usedShare}%` }} />
          </div>
        </div>
      </Card>

      {error && (
        <p className="rounded-lg bg-error-container px-4 py-3 text-sm text-error" role="alert">
          {error}
        </p>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        {plans.map((p) => {
          const current = p.tier === s.tier;
          const up = RANK[p.tier] > RANK[s.tier];
          return (
            <Card key={p.tier} className={`flex flex-col p-5 ${current ? "border-ink" : ""}`}>
              <div className="flex items-center justify-between">
                <h2 className="font-semibold text-ink">{p.name}</h2>
                {current && <Badge tone="ok">Current</Badge>}
              </div>
              <p className="mt-3 text-3xl font-semibold tracking-tight text-ink">
                {p.price}
                <span className="text-base font-normal text-slate"> / month</span>
              </p>
              <p className="mt-1 flex items-center gap-2 text-sm text-ink">
                <Check className="h-4 w-4 text-coral" aria-hidden /> {p.conversations}
              </p>
              <div className="mt-auto pt-6">
                {current ? (
                  <p className="text-sm text-slate">Your plan</p>
                ) : up ? (
                  <button type="button" disabled={busy !== null} onClick={() => choose(p.tier)} className={`${buttonClass.primary} w-full`}>
                    {busy === p.tier ? "Opening Paystack…" : `Upgrade to ${p.name}`}
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={busy !== null}
                    onClick={() => (p.tier === "free" ? setConfirmFree(true) : choose(p.tier))}
                    className={`${buttonClass.secondary} w-full`}
                  >
                    {busy === p.tier ? (p.tier === "free" ? "Switching…" : "Opening Paystack…") : `Switch to ${p.name}`}
                  </button>
                )}
              </div>
            </Card>
          );
        })}
      </div>

      <Card className="border-dashed p-5">
        <h2 className="font-semibold text-ink">Payment history</h2>
        <p className="mt-1 text-sm text-slate">Receipts for plan payments will be listed here once Forr records them. For now, Paystack emails a receipt for each payment.</p>
      </Card>

      <Dialog open={confirmFree} onClose={() => setConfirmFree(false)} title="Switch to Free?">
        <div className="space-y-4 text-sm">
          <p className="text-ink">
            The limit drops to 50 conversations a month straight away. If you&apos;ve already used more this month, the agent pauses for new customers until next month. There&apos;s no refund for the rest of this month.
          </p>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={() => setConfirmFree(false)} className={buttonClass.secondary}>
              Keep {planName(s.tier)}
            </button>
            <button type="button" disabled={busy !== null} onClick={() => choose("free")} className={buttonClass.primary}>
              {busy === "free" ? "Switching…" : "Switch to Free"}
            </button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
