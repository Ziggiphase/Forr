"use client";

import { useEffect } from "react";
import * as Sentry from "@sentry/nextjs";

// A page crashed while rendering. The error goes to Sentry; the visitor gets a way out.
export default function PageError({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  useEffect(() => {
    Sentry.captureException(error);
  }, [error]);

  return (
    <main className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center gap-3 px-4 text-center">
      <h1 className="text-xl font-semibold text-ink">Something went wrong</h1>
      <p className="text-sm text-slate">We&apos;ve been told about it. Try again, or come back in a minute.</p>
      <button type="button" onClick={() => retry()} className="mt-2 rounded-lg bg-coral px-5 py-2.5 text-sm font-semibold text-white hover:bg-coral-hover">
        Try again
      </button>
    </main>
  );
}
