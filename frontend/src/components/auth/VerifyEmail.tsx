"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { MailCheck } from "lucide-react";
import { Alert, AuthCard, errorMessage, TextLink } from "./AuthUI";

type Status = "checking" | "verified" | "failed";

/** Two modes: after sign-up ("check your inbox"), or opened from the email link (?token=…). */
export default function VerifyEmail() {
  const params = useSearchParams();
  const token = params.get("token");
  const email = params.get("email");
  return token ? <CheckToken token={token} /> : <CheckInbox email={email} />;
}

function CheckToken({ token }: { token: string }) {
  const [status, setStatus] = useState<Status>("checking");
  const [message, setMessage] = useState("");
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return; // React dev mode runs effects twice; verify once.
    started.current = true;
    (async () => {
      try {
        const res = await fetch(`/api/v1/auth/verify-email?token=${encodeURIComponent(token)}`);
        if (res.ok) return setStatus("verified");
        setMessage(await errorMessage(res, "This link is invalid or has expired."));
        setStatus("failed");
      } catch {
        setMessage("Can't reach Forr right now. Please try the link again.");
        setStatus("failed");
      }
    })();
  }, [token]);

  if (status === "checking") return <AuthCard title="Verifying your email…" subtitle="This only takes a moment." />;
  if (status === "verified")
    return (
      <AuthCard title="Email verified" subtitle="Your account is ready.">
        <Link href="/login?next=/onboarding" className="inline-flex w-full justify-center rounded-lg bg-coral px-5 py-3 text-sm font-semibold text-white hover:bg-coral-hover">
          Log in to set up your business
        </Link>
      </AuthCard>
    );
  return (
    <AuthCard title="That link didn't work">
      <Alert>{message}</Alert>
      <p className="mt-6 text-sm text-slate">
        Links expire after 24 hours. <TextLink href="/login">Log in</TextLink> and we&apos;ll offer to send a new one.
      </p>
    </AuthCard>
  );
}

function CheckInbox({ email }: { email: string | null }) {
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  async function resend() {
    if (!email) return;
    setBusy(true);
    await fetch("/api/v1/auth/resend-verification", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email }),
    }).catch(() => null);
    setBusy(false);
    setSent(true);
  }

  return (
    <AuthCard
      title="Check your inbox"
      subtitle={email ? <>We sent a verification link to <span className="font-medium text-ink">{email}</span>.</> : "We sent you a verification link."}
    >
      <MailCheck className="h-10 w-10 text-coral" aria-hidden />
      <p className="mt-4 text-slate">Click the link in the email to activate your account. It works for 24 hours.</p>
      {email && (
        <div className="mt-6">
          {sent ? (
            <Alert tone="success">If that account still needs verifying, a new link is on its way.</Alert>
          ) : (
            <button
              type="button"
              onClick={resend}
              disabled={busy}
              className="rounded-lg border border-line px-4 py-2 text-sm font-medium text-ink hover:border-ink disabled:opacity-60"
            >
              {busy ? "Sending…" : "Resend the email"}
            </button>
          )}
        </div>
      )}
      <p className="mt-8 text-sm text-slate">
        Already verified? <TextLink href="/login">Log in</TextLink>
      </p>
    </AuthCard>
  );
}
