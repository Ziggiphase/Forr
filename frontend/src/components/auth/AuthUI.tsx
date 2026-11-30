"use client";

import Link from "next/link";

// Shared pieces for the log in, sign up and password pages.

export function AuthCard({ title, subtitle, children }: { title: string; subtitle?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <div className="w-full max-w-md">
      <h1 className="font-serif text-4xl leading-tight text-ink">{title}</h1>
      {subtitle && <p className="mt-2 text-slate">{subtitle}</p>}
      <div className="mt-8">{children}</div>
    </div>
  );
}

export function Field({
  label,
  hint,
  ...input
}: React.InputHTMLAttributes<HTMLInputElement> & { label: string; hint?: string }) {
  return (
    <label className="block text-sm font-medium text-ink">
      {label}
      <input
        {...input}
        className="mt-1 w-full rounded-lg border-line text-base focus:border-coral focus:ring-coral"
      />
      {hint && <span className="mt-1 block text-xs font-normal text-slate">{hint}</span>}
    </label>
  );
}

export function SubmitButton({ busy, children, busyText }: { busy: boolean; children: React.ReactNode; busyText: string }) {
  return (
    <button
      type="submit"
      disabled={busy}
      className="w-full rounded-lg bg-coral px-5 py-3 text-sm font-semibold text-white hover:bg-coral-hover disabled:opacity-60"
    >
      {busy ? busyText : children}
    </button>
  );
}

export function Alert({ tone = "error", children }: { tone?: "error" | "success" | "info"; children: React.ReactNode }) {
  const tones = {
    error: "bg-error-container text-error",
    success: "bg-sky-tint text-ink",
    info: "bg-mist text-ink",
  };
  return (
    <div className={`rounded-lg px-4 py-3 text-sm ${tones[tone]}`} role={tone === "error" ? "alert" : "status"}>
      {children}
    </div>
  );
}

export function TextLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <Link href={href} className="font-medium text-coral hover:text-coral-hover">
      {children}
    </Link>
  );
}

/** Turn a FastAPI error body into one readable sentence. */
export async function errorMessage(res: Response, fallback: string): Promise<string> {
  const data = await res.json().catch(() => null);
  if (typeof data?.detail === "string") return data.detail;
  if (Array.isArray(data?.detail)) return "Please check the form and try again.";
  return fallback;
}

/** Only allow redirects to paths on this site, never to another domain. */
export function safeNext(next: string | null): string | null {
  return next && next.startsWith("/") && !next.startsWith("//") ? next : null;
}
