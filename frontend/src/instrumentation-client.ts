import * as Sentry from "@sentry/nextjs";

// Browser errors go to Sentry (roadmap 13h, docs/monitoring.md). Without NEXT_PUBLIC_SENTRY_DSN
// (local development) nothing is sent.
Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT ?? "development",
  release: process.env.NEXT_PUBLIC_VERCEL_GIT_COMMIT_SHA,
  // Errors only: no performance tracing or session replays, which use up the free quota.
  tracesSampleRate: 0,
  // No user details or login cookies in error reports.
  dataCollection: { userInfo: false, cookies: false },
});

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart;
