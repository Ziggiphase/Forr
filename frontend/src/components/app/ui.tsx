import Link from "next/link";
import { AlertTriangle, RefreshCw, SearchX } from "lucide-react";

// Building blocks for the logged-in app pages, including the four page states
// every page needs (Site Blueprint, build rules): loading, empty, error, not found.

export function PageHeader({ title, subtitle, action }: { title: string; subtitle?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-ink">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate">{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}

export function Card({ children, className = "" }: { children: React.ReactNode; className?: string }) {
  return <div className={`rounded-xl border border-line bg-white ${className}`}>{children}</div>;
}

export function Badge({ tone = "muted", children }: { tone?: "ok" | "attention" | "muted" | "off"; children: React.ReactNode }) {
  const tones = {
    ok: "bg-sky-tint text-ink",
    attention: "bg-coral-tint text-coral-hover",
    muted: "bg-mist text-slate",
    off: "bg-mist text-slate line-through",
  };
  return <span className={`inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded-lg bg-mist ${className}`} aria-hidden />;
}

export function LoadingCards({ count = 3 }: { count?: number }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3" role="status" aria-label="Loading">
      {Array.from({ length: count }, (_, i) => (
        <Skeleton key={i} className="h-36" />
      ))}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <Card className="flex flex-col items-start gap-3 p-6" >
      <AlertTriangle className="h-6 w-6 text-coral" aria-hidden />
      <p className="font-medium text-ink" role="alert">{message}</p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="inline-flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-sm font-medium text-ink hover:border-ink">
          <RefreshCw className="h-4 w-4" aria-hidden /> Try again
        </button>
      )}
    </Card>
  );
}

export function NotFoundState({ what = "page" }: { what?: string }) {
  return (
    <Card className="flex flex-col items-start gap-3 p-6">
      <SearchX className="h-6 w-6 text-slate" aria-hidden />
      <p className="font-medium text-ink">We couldn&apos;t find that {what}.</p>
      <p className="text-sm text-slate">It may have been deleted, or the link is wrong.</p>
      <Link href="/dashboard" className="text-sm font-medium text-coral hover:text-coral-hover">
        Back to your businesses
      </Link>
    </Card>
  );
}

export function EmptyState({ icon, title, text, action }: { icon: React.ReactNode; title: string; text: string; action?: React.ReactNode }) {
  return (
    <Card className="flex flex-col items-center gap-3 px-6 py-12 text-center">
      <div className="text-coral">{icon}</div>
      <p className="text-lg font-semibold text-ink">{title}</p>
      <p className="max-w-md text-sm text-slate">{text}</p>
      {action}
    </Card>
  );
}

export const buttonClass = {
  primary: "inline-flex items-center justify-center gap-2 rounded-lg bg-coral px-4 py-2 text-sm font-semibold text-white hover:bg-coral-hover disabled:opacity-60",
  secondary: "inline-flex items-center justify-center gap-2 rounded-lg border border-line bg-white px-4 py-2 text-sm font-medium text-ink hover:border-ink disabled:opacity-60",
};

export const inputClass = "mt-1 w-full rounded-lg border-line text-sm focus:border-coral focus:ring-coral";
