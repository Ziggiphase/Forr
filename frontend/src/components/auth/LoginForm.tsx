"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Alert, AuthCard, errorMessage, Field, safeNext, SubmitButton, TextLink } from "./AuthUI";

type Problem = { kind: "error"; message: string } | { kind: "unverified"; email: string } | null;

export default function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<Problem>(null);
  const [resent, setResent] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setProblem(null);
    setResent(false);
    try {
      const res = await fetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ username: email, password }),
      });
      if (res.status === 403) {
        const message = await errorMessage(res, "You can't log in right now.");
        // Unverified email gets a "resend" button; anything else (e.g. a suspended account) is just shown.
        setProblem(/verif/i.test(message) ? { kind: "unverified", email } : { kind: "error", message });
        return;
      }
      if (!res.ok) {
        setProblem({ kind: "error", message: await errorMessage(res, "Log in failed. Please try again.") });
        return;
      }
      // The backend has set the session cookies (httpOnly); nothing to store here.
      if (next) return router.push(next);
      // A new owner with no business yet goes to onboarding (Site Blueprint, section 8).
      const biz = await fetch("/api/v1/businesses");
      const list = biz.ok ? await biz.json() : [];
      router.push(Array.isArray(list) && list.length === 0 ? "/onboarding" : "/dashboard");
    } catch {
      setProblem({ kind: "error", message: "Can't reach Forr right now. Check your connection and try again." });
    } finally {
      setBusy(false);
    }
  }

  async function resend(address: string) {
    await fetch("/api/v1/auth/resend-verification", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: address }),
    }).catch(() => null);
    setResent(true);
  }

  return (
    <AuthCard title="Welcome back" subtitle={<>New to Forr? <TextLink href="/signup">Start a free trial</TextLink></>}>
      <form onSubmit={onSubmit} className="space-y-5">
        {params.get("reset") === "1" && <Alert tone="success">Your password has been changed. Log in with the new one.</Alert>}
        {problem?.kind === "error" && <Alert>{problem.message}</Alert>}
        {problem?.kind === "unverified" && (
          <Alert tone="info">
            Please verify your email first. Check your inbox for the link.{" "}
            {resent ? (
              <span className="font-medium">We&apos;ve sent a new link.</span>
            ) : (
              <button type="button" onClick={() => resend(problem.email)} className="font-medium text-coral underline">
                Resend the email
              </button>
            )}
          </Alert>
        )}
        <Field label="Email" type="email" name="email" autoComplete="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
        <div>
          <Field
            label="Password"
            type="password"
            name="password"
            autoComplete="current-password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
          />
          <p className="mt-2 text-right text-sm">
            <TextLink href="/forgot-password">Forgot password?</TextLink>
          </p>
        </div>
        <SubmitButton busy={busy} busyText="Logging in…">
          Log in
        </SubmitButton>
      </form>
    </AuthCard>
  );
}
