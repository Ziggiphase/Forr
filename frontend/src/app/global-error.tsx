"use client";

import { useEffect } from "react";
import * as Sentry from "@sentry/nextjs";

// The root layout itself crashed, so no site styles are available here: plain inline styles only.
export default function GlobalError({ error, retry }: { error: Error & { digest?: string }; retry: () => void }) {
  useEffect(() => {
    Sentry.captureException(error);
  }, [error]);

  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui, sans-serif", display: "grid", placeItems: "center", minHeight: "100vh", margin: 0, padding: 16, textAlign: "center" }}>
        <div>
          <h1 style={{ fontSize: 20 }}>Something went wrong</h1>
          <p style={{ color: "#555" }}>We&apos;ve been told about it. Please try again.</p>
          <button type="button" onClick={() => retry()} style={{ padding: "10px 20px", borderRadius: 8, border: 0, background: "#e8584a", color: "#fff", fontWeight: 600 }}>
            Try again
          </button>
        </div>
      </body>
    </html>
  );
}
