"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { plans } from "@/lib/site";
import { Alert, AuthCard, errorMessage, Field, SubmitButton, TextLink } from "./AuthUI";

// The plan picked on Pricing is remembered for onboarding. Browser storage is only a convenience.
const PLAN_KEY = "forr_signup_plan";

export default function SignupForm() {
  const router = useRouter();
  const params = useSearchParams();
  const plan = plans.find((p) => p.tier === params.get("plan"));
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = (key: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement>) => setForm({ ...form, [key]: e.target.value });

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    if (form.password.length < 8) return setError("Your password needs at least 8 characters.");
    if (!agreed) return setError("Please accept the terms to continue.");
    setBusy(true);
    try {
      const res = await fetch("/api/v1/auth/signup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(form),
      });
      if (!res.ok) {
        const message = await errorMessage(res, "We couldn't create your account. Please try again.");
        return setError(message === "Email already registered" ? "An account with this email already exists. Log in instead." : message);
      }
      try {
        if (plan) localStorage.setItem(PLAN_KEY, plan.tier);
      } catch {
        // Storage can be blocked; the plan can still be chosen later in Billing.
      }
      router.push(`/verify-email?email=${encodeURIComponent(form.email)}`);
    } catch {
      setError("Can't reach Forr right now. Check your connection and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Start your free trial" subtitle={<>Already have an account? <TextLink href="/login">Log in</TextLink></>}>
      <form onSubmit={onSubmit} className="space-y-5" noValidate>
        {plan && (
          <Alert tone="info">
            You chose <span className="font-semibold">{plan.name}</span> ({plan.price} a month). You start on Free and can upgrade any
            time in Billing.
          </Alert>
        )}
        {error && <Alert>{error}</Alert>}
        <Field label="Your name" name="name" autoComplete="name" required value={form.name} onChange={set("name")} />
        <Field label="Email" type="email" name="email" autoComplete="email" required value={form.email} onChange={set("email")} />
        <Field
          label="Password"
          type="password"
          name="password"
          autoComplete="new-password"
          required
          minLength={8}
          hint="At least 8 characters."
          value={form.password}
          onChange={set("password")}
        />
        <label className="flex items-start gap-3 text-sm text-slate">
          <input
            type="checkbox"
            checked={agreed}
            onChange={(e) => setAgreed(e.target.checked)}
            className="mt-0.5 rounded border-line text-coral focus:ring-coral"
          />
          <span>
            I agree to the <TextLink href="/terms">terms</TextLink> and <TextLink href="/privacy">privacy policy</TextLink>.
          </span>
        </label>
        <SubmitButton busy={busy} busyText="Creating your account…">
          Create account
        </SubmitButton>
      </form>
    </AuthCard>
  );
}
