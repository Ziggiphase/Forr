"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { CircleCheck, CircleX, Loader2, MessageCircle } from "lucide-react";
import DeliveryTracker from "@/components/pay/DeliveryTracker";
import { fetchOrder, Lines, naira, NotFound, Panel, type PublicOrder, shortRef, Shop } from "@/components/pay/Order";

// Site Blueprint: Receipt card. "Paid" is shown only once Forr has confirmed with Paystack,
// never just because Paystack sent the customer back here.

const TRIES = 10; // about 30 seconds of checking
const WAIT_MS = 3000;

type View = { kind: "loading" } | { kind: "order"; order: PublicOrder; stillChecking: boolean } | { kind: "missing" } | { kind: "error"; message: string };

export default function ReceiptPage() {
  const { reference } = useParams<{ reference: string }>();
  const [view, setView] = useState<View>({ kind: "loading" });

  useEffect(() => {
    let stopped = false;
    let tries = 0;
    const check = async () => {
      try {
        const order = await fetchOrder(`/pay/${reference}/status`);
        if (stopped) return;
        if (!order) return setView({ kind: "missing" });
        tries += 1;
        const waiting = order.status === "pending" && tries < TRIES;
        setView({ kind: "order", order, stillChecking: waiting });
        if (waiting) setTimeout(check, WAIT_MS);
      } catch (err) {
        if (!stopped) setView({ kind: "error", message: err instanceof Error ? err.message : "Something went wrong." });
      }
    };
    check();
    return () => {
      stopped = true;
    };
  }, [reference]);

  if (view.kind === "missing") return <NotFound />;
  if (view.kind === "error")
    return (
      <Panel>
        <p className="text-sm text-error" role="alert">
          {view.message}
        </p>
      </Panel>
    );
  if (view.kind === "loading" || (view.order.status === "pending" && view.stillChecking))
    return (
      <Panel>
        <div className="flex flex-col items-center gap-3 py-6 text-center" role="status">
          <Loader2 className="h-8 w-8 animate-spin text-coral" aria-hidden />
          <p className="font-semibold text-ink">Confirming your payment…</p>
          <p className="text-sm text-slate">This usually takes a few seconds. Please keep this page open.</p>
        </div>
      </Panel>
    );

  const o = view.order;
  const backToChat = o.chat_link ? (
    <a href={o.chat_link} className="mt-6 flex w-full items-center justify-center gap-2 rounded-lg bg-ink px-5 py-3.5 text-base font-semibold text-white">
      <MessageCircle className="h-5 w-5" aria-hidden /> Back to chat
    </a>
  ) : (
    <p className="mt-6 text-center text-sm text-slate">You can close this page and go back to your chat.</p>
  );

  if (o.status === "success")
    return (
      <Panel>
        <div className="flex flex-col items-center text-center">
          <CircleCheck className="h-12 w-12 text-coral" aria-hidden />
          <h1 className="mt-3 text-2xl font-semibold text-ink">{o.delivery_status === "received" ? "Order complete" : "Payment received"}</h1>
          <p className="mt-1 text-sm text-slate">
            {naira(o.amount_kobo)} paid to {o.business_name}
            {o.paid_at && ` on ${new Date(o.paid_at).toLocaleString("en-NG", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}`}.
          </p>
        </div>
        <div className="mt-6 border-t border-line pt-4">
          <Lines order={o} />
          <p className="mt-4 text-xs text-slate">Order reference {shortRef(o.reference)}</p>
        </div>
        <DeliveryTracker order={o} onChange={(order) => setView({ kind: "order", order, stillChecking: false })} />
        {backToChat}
      </Panel>
    );

  if (o.status === "failed")
    return (
      <Panel>
        <div className="flex flex-col items-center text-center">
          <CircleX className="h-12 w-12 text-error" aria-hidden />
          <h1 className="mt-3 text-2xl font-semibold text-ink">Payment didn&apos;t go through</h1>
          <p className="mt-1 text-sm text-slate">You weren&apos;t charged. You can try again with the same or another method.</p>
        </div>
        <Link href={`/pay/${o.reference}`} className="mt-6 flex w-full items-center justify-center rounded-lg bg-coral px-5 py-3.5 text-base font-semibold text-white hover:bg-coral-hover">
          Try again
        </Link>
      </Panel>
    );

  if (o.status === "expired")
    return (
      <Panel>
        <Shop name={o.business_name} />
        <p className="mt-6 text-sm text-ink">This link has expired. Ask in the chat for a new one.</p>
        {backToChat}
      </Panel>
    );

  // Still pending after checking for a while.
  return (
    <Panel>
      <Shop name={o.business_name} />
      <h1 className="mt-6 text-xl font-semibold text-ink">We haven&apos;t had confirmation yet</h1>
      <p className="mt-2 text-sm text-slate">
        If you paid, {o.business_name} will see it as soon as Paystack confirms, and you&apos;ll get a message in your chat. If you didn&apos;t finish paying, you can pay
        now.
      </p>
      <Link href={`/pay/${o.reference}`} className="mt-6 flex w-full items-center justify-center rounded-lg border border-line px-5 py-3 text-sm font-semibold text-ink">
        Go to payment
      </Link>
      {backToChat}
    </Panel>
  );
}
