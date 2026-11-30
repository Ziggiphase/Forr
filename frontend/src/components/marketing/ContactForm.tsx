"use client";

import { useState } from "react";
import { CheckCircle2 } from "lucide-react";

type State = { kind: "idle" } | { kind: "sending" } | { kind: "sent" } | { kind: "error"; message: string };

const field = "mt-1 w-full rounded-lg border-line text-base focus:border-coral focus:ring-coral";

export default function ContactForm() {
  const [state, setState] = useState<State>({ kind: "idle" });

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    setState({ kind: "sending" });
    try {
      const res = await fetch("/api/v1/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name: form.get("name"), email: form.get("email"), message: form.get("message") }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        const detail = Array.isArray(data?.detail) ? "Please check the form and try again." : data?.detail;
        throw new Error(detail || "We couldn't send your message. Please try again.");
      }
      setState({ kind: "sent" });
    } catch (err) {
      setState({ kind: "error", message: err instanceof Error ? err.message : "Something went wrong." });
    }
  }

  if (state.kind === "sent") {
    return (
      <div className="rounded-2xl border border-line bg-white p-8" role="status">
        <CheckCircle2 className="h-8 w-8 text-coral" aria-hidden />
        <h2 className="mt-4 text-xl font-semibold text-ink">Message sent</h2>
        <p className="mt-2 text-slate">Thanks for getting in touch. We&apos;ll reply to your email.</p>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="space-y-5 rounded-2xl border border-line bg-white p-6 sm:p-8">
      <label className="block text-sm font-medium text-ink">
        Name
        <input name="name" required maxLength={100} autoComplete="name" className={field} />
      </label>
      <label className="block text-sm font-medium text-ink">
        Email
        <input name="email" type="email" required autoComplete="email" className={field} />
      </label>
      <label className="block text-sm font-medium text-ink">
        Message
        <textarea name="message" required minLength={10} maxLength={5000} rows={6} className={field} />
      </label>
      {state.kind === "error" && (
        <p className="rounded-lg bg-error-container px-4 py-3 text-sm text-error" role="alert">
          {state.message}
        </p>
      )}
      <button
        type="submit"
        disabled={state.kind === "sending"}
        className="w-full rounded-lg bg-coral px-5 py-3 text-sm font-semibold text-white hover:bg-coral-hover disabled:opacity-60"
      >
        {state.kind === "sending" ? "Sending…" : "Send message"}
      </button>
    </form>
  );
}
