"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect } from "react";
import { Check } from "lucide-react";
import BusinessForm from "@/components/app/BusinessForm";
import { Card, ErrorState, NotFoundState, Skeleton } from "@/components/app/ui";
import { api } from "@/lib/api";
import type { Business } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";
import { AgentStep, ChannelStep, ProductStep } from "./Steps";

// Site Blueprint: Onboarding card. The step and business live in the address
// (?business=<id>&step=2), so a refresh keeps your place.

const STEPS = ["Your business", "Connect a channel", "Add products", "Your AI agent"];

export default function Onboarding() {
  const router = useRouter();
  const params = useSearchParams();
  const businessId = params.get("business");
  const step = businessId ? Math.min(4, Math.max(2, Number(params.get("step")) || 2)) : 1;

  const go = useCallback((id: string, next: number) => router.replace(`/onboarding?business=${id}&step=${next}`), [router]);

  return (
    <div className="min-h-screen bg-warm">
      <header className="flex items-center justify-between px-4 py-4 sm:px-8">
        <span className="text-xl font-semibold tracking-tight text-ink">Forr</span>
        {businessId && (
          <Link href={`/dashboard/businesses/${businessId}`} className="text-sm font-medium text-slate hover:text-ink">
            Skip setup
          </Link>
        )}
      </header>
      <main className="mx-auto w-full max-w-2xl px-4 pb-16 sm:px-6">
        <ol className="mb-8 flex flex-wrap gap-2" aria-label="Setup steps">
          {STEPS.map((label, i) => {
            const n = i + 1;
            const done = n < step;
            return (
              <li
                key={label}
                aria-current={n === step ? "step" : undefined}
                className={`flex items-center gap-2 rounded-full px-3 py-1 text-xs font-medium ${
                  n === step ? "bg-ink text-white" : done ? "bg-white text-ink" : "bg-white/60 text-slate"
                }`}
              >
                {done ? <Check className="h-3.5 w-3.5" aria-hidden /> : <span>{n}</span>}
                {label}
              </li>
            );
          })}
        </ol>
        {step === 1 ? <FirstStep onCreated={(b) => go(b.id, 2)} /> : <LaterSteps businessId={businessId!} step={step} go={go} />}
      </main>
    </div>
  );
}

function FirstStep({ onCreated }: { onCreated: (b: Business) => void }) {
  const router = useRouter();
  // An owner who already has a business never sees onboarding again (Site Blueprint).
  const [state, reload] = useLoad(useCallback(() => api<Business[]>("/businesses"), []));
  const hasBusiness = state.status === "ready" && state.data.length > 0;
  useEffect(() => {
    if (hasBusiness) router.replace("/dashboard");
  }, [hasBusiness, router]);

  if (state.status === "loading" || hasBusiness) return <Skeleton className="h-96" />;
  if (state.status === "error") return <ErrorState message={state.message} onRetry={reload} />;
  return (
    <Card className="p-6 sm:p-8">
      <h1 className="font-serif text-4xl text-ink">Tell us about your business</h1>
      <p className="mt-2 text-slate">This takes about a minute. You can change it later.</p>
      <div className="mt-8">
        <BusinessForm submitLabel="Continue" onCreated={onCreated} />
      </div>
    </Card>
  );
}

function LaterSteps({ businessId, step, go }: { businessId: string; step: number; go: (id: string, next: number) => void }) {
  const [state, reload] = useLoad(useCallback(() => api<Business>(`/businesses/${businessId}`), [businessId]));
  if (state.status === "loading") return <Skeleton className="h-96" />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;

  const business = state.data;
  const next = () => go(business.id, step + 1);
  if (step === 2) return <ChannelStep business={business} onNext={next} />;
  if (step === 3) return <ProductStep business={business} onNext={next} />;
  return <AgentStep business={business} />;
}
