"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Alert, AuthCard, errorMessage, Field, SubmitButton, TextLink } from "./AuthUI";

export function ForgotPasswordForm() {
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await fetch("/api/v1/auth/forgot-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email }),
      });
      if (!res.ok) return setError(await errorMessage(res, "Something went wrong. Please try again."));
      setDone(true);
    } catch {
      setError("Can't reach Forr right now. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  if (done)
    return (
      <AuthCard title="Check your inbox">
        {/* Same message whether or not the account exists, so this page can't reveal who has an account. */}
        <Alert tone="success">If an account exists for {email}, we&apos;ve sent a link to reset the password. It works for 1 hour.</Alert>
        <p className="mt-6 text-sm text-slate">
          <TextLink href="/login">Back to log in</TextLink>
        </p>
      </AuthCard>
    );

  return (
    <AuthCard title="Forgot your password?" subtitle="Enter your email and we'll send you a link to choose a new one.">
      <form onSubmit={onSubmit} className="space-y-5">
        {error && <Alert>{error}</Alert>}
        <Field label="Email" type="email" name="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <SubmitButton busy={busy} busyText="Sending…">
          Send reset link
        </SubmitButton>
        <p className="text-center text-sm text-slate">
          <TextLink href="/login">Back to log in</TextLink>
        </p>
      </form>
    </AuthCard>
  );
}

export function ResetPasswordForm() {
  const router = useRouter();
  const token = useSearchParams().get("token");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  if (!token)
    return (
      <AuthCard title="This link isn't complete">
        <Alert>The reset link is missing its code. Open the link from your email again, or ask for a new one.</Alert>
        <p className="mt-6 text-sm">
          <TextLink href="/forgot-password">Get a new link</TextLink>
        </p>
      </AuthCard>
    );

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (password.length < 8) return setError("Your password needs at least 8 characters.");
    if (password !== confirm) return setError("The two passwords don't match.");
    setBusy(true);
    try {
      const res = await fetch("/api/v1/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });
      if (!res.ok) return setError(await errorMessage(res, "This link is invalid or has expired."));
      router.push("/login?reset=1");
    } catch {
      setError("Can't reach Forr right now. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Choose a new password">
      <form onSubmit={onSubmit} className="space-y-5" noValidate>
        {error && (
          <Alert>
            {error}{" "}
            {error.includes("expired") && <TextLink href="/forgot-password">Get a new link</TextLink>}
          </Alert>
        )}
        <Field label="New password" type="password" autoComplete="new-password" required hint="At least 8 characters." value={password} onChange={(e) => setPassword(e.target.value)} />
        <Field label="Repeat new password" type="password" autoComplete="new-password" required value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        <SubmitButton busy={busy} busyText="Saving…">
          Save new password
        </SubmitButton>
      </form>
    </AuthCard>
  );
}
