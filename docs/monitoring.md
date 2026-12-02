# Monitoring (roadmap 13h)

Errors from the backend, the worker and the website go to **Sentry**. Log lines on Render are
JSON and carry IDs, so you can find everything about one request or one conversation.

## What you get

- **Every error, once, with context.** Each Sentry error is tagged with:
  - `request_id`: one per API call. The backend also returns it as the `X-Request-ID` header.
  - `business_id`
  - `conversation_id`: for errors while answering a customer.
- **AI failures are tagged `component=groq`.** That covers no key, an error from Groq and timeouts.
  Each failure is one Sentry event, so an alert can watch for them.
- **No customer data.** Message text, emails and cookies are not sent to Sentry. Only the error
  and the IDs above are.
- **Searchable logs.** In Render's Logs tab, search for a `conversation_id` or `request_id` value
  to see every line for it.

## Set up (once)

1. Make a free account at sentry.io. Create two projects: **Python (FastAPI)** named
   `forr-backend`, and **Next.js** named `forr-frontend`. Each one shows a **DSN** (a URL).
2. Render (backend service) → Environment:
   - `SENTRY_DSN` = the forr-backend DSN
   - `SENTRY_ENVIRONMENT` = `production`
3. Vercel (project) → Settings → Environment Variables, for Production:
   - `NEXT_PUBLIC_SENTRY_DSN` = the forr-frontend DSN
   - `NEXT_PUBLIC_SENTRY_ENVIRONMENT` = `production`

   Then redeploy, because Next reads these at build time.
4. Check it works. A DSN is not a secret, but don't paste it into chats anyway.
   - **Backend:** send a message to a business whose AI is unavailable, or ask me for a test error
     route. An "AI call failed" issue should show up in forr-backend within a minute.
   - **Frontend:** in the browser console on the live site, run
     `setTimeout(() => { throw new Error("Sentry test") })`.
     It should show up in forr-frontend within a minute.

## Alerts

In Sentry → Alerts → Create Alert, make these for forr-backend. Send them to your email, or install
the Sentry mobile app for push notifications.

| Alert | Type | When | Why |
|---|---|---|---|
| **Groq is failing** | Number of errors | `component:groq`, more than **5** in **10 minutes** | Customers are getting the "a person will reply" fallback instead of the AI |
| **Error spike** | Number of errors | all errors, more than **20** in **1 hour** | Something broke after a deploy |
| **New problem** | Issues | a new issue is created | First sight of any new bug |

Make the "New problem" alert for forr-frontend too.

## Not yet

- **Readable frontend stack traces** need source maps uploaded at build time. That needs
  `withSentryConfig` and a Sentry auth token in Vercel. Do it if minified traces get in the way.
- **Performance tracing** is off (`traces_sample_rate=0`) to stay inside the free quota.
