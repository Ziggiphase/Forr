import * as Sentry from "@sentry/nextjs";

// Server-side errors (rendering, the /api rewrite's proxy, route handlers) go to Sentry too.
export function register() {
  if (process.env.NEXT_RUNTIME === "nodejs" || process.env.NEXT_RUNTIME === "edge") {
    Sentry.init({
      dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
      environment: process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT ?? "development",
      release: process.env.VERCEL_GIT_COMMIT_SHA,
      tracesSampleRate: 0,
      // No user details or login cookies in error reports.
      dataCollection: { userInfo: false, cookies: false },
    });
  }
}

export const onRequestError = Sentry.captureRequestError;
