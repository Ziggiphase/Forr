"use client";

import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Lock } from "lucide-react";
import { fetchOrder, Lines, naira, NotFound, Panel, type PublicOrder, Shop } from "@/components/pay/Order";

// Site Blueprint: Checkout card. The customer checks the order, gives an email, and pays on Paystack.

type Load = { kind: "loading" } | { kind: "ready"; order: PublicOrder } | { kind: "missing" } | { kind: "error"; message: string };

export default function CheckoutPage() {
  const { reference } = useParams<{ reference: string }>();
  const router = useRouter();
  const [load, setLoad] = useState<Load>({ kind: "loading" });
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchOrder(`/pay/${reference}`).then(
      (order) => setLoad(order ? { kind: "ready", order } : { kind: "missing" }),
      (err) => setLoad({ kind: "error", message: err.message }),
    );
  }, [reference]);

  // An order that's already paid shows its receipt instead of charging twice.
  const paid = load.kind === "ready" && load.order.status === "success";
  useEffect(() => {
    if (paid) router.replace(`/pay/${reference}/done`);
  }, [paid, reference, router]);

  async function pay(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setError("Enter a valid email address for your receipt.");
    setBusy(true);
    try {
      const res = await fetch(`/api/v1/pay/${reference}/start`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      const data = await res.json().catch(() => null);
      if (!res.ok) throw new Error(typeof data?.detail === "string" ? data.detail : "Payment is unavailable right now. Please try again shortly.");
      window.location.assign(data.authorization_url); // Paystack's secure payment page
    } catch (err) {
      setError(err instanceof Error ? err.message : "Payment is unavailable right now. Please try again shortly.");
      setBusy(false);
    }
  }

  if (load.kind === "loading" || paid)
    return (
      <Panel>
        <div className="space-y-3" role="status" aria-label="Loading your order">
          <div className="h-11 w-40 animate-pulse rounded-lg bg-mist" />
          <div className="h-24 animate-pulse rounded-lg bg-mist" />
        </div>
      </Panel>
    );
  if (load.kind === "missing") return <NotFound />;
  if (load.kind === "error")
    return (
      <Panel>
        <p className="text-sm text-error" role="alert">
          {load.message}
        </p>
      </Panel>
    );

  const order = load.order;
  return (
    <Panel>
      <Shop name={order.business_name} />
      <div className="mt-6">
        <Lines order={order} />
      </div>

      {order.status === "expired" ? (
        <p className="mt-6 rounded-lg bg-coral-tint px-4 py-3 text-sm text-ink" role="alert">
          This link has expired. Ask in the chat for a new one.
        </p>
      ) : (
        <form onSubmit={pay} noValidate className="mt-6 space-y-4 border-t border-line pt-6">
          <label className="block text-sm font-medium text-ink">
            Email for your receipt
            <input
              type="email"
              inputMode="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-1 w-full rounded-lg border-line text-base focus:border-coral focus:ring-coral"
            />
          </label>
          {error && (
            <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" disabled={busy} className="flex w-full items-center justify-center gap-2 rounded-lg bg-coral px-5 py-3.5 text-base font-semibold text-white hover:bg-coral-hover disabled:opacity-60">
            <Lock className="h-4 w-4" aria-hidden />
            {busy ? "Opening Paystack…" : `Pay ${naira(order.amount_kobo)}`}
          </button>
          <p className="text-center text-xs text-slate">You&apos;ll pay on Paystack&apos;s secure page by card, bank transfer or USSD.</p>
        </form>
      )}
    </Panel>
  );
}
