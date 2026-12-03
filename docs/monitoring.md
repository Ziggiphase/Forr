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

Sentry's screens: **Monitors → Alerts → Create Alert**. Each alert is built as
**When** (what starts it), **If** (filters), **Then** (who gets told). Make these two:

### 1. "Forr: new or growing problem" (any new bug, either project)

1. **Source:** *Alert on all issues in selected projects*. Pick **forr-backend** and **forr-frontend**.
2. **Environment:** `production`.
3. **When:** add all three of these:
   - *A new issue is created*
   - *An issue escalates*
   - *A resolved issue regresses*
4. **If:** leave empty.
5. **Then:** *Notify on preferred channel* → **Member** → yourself.
6. **Throttling:** 30 minutes. **Name:** "Forr: new or growing problem". Click **Create Alert**.

### 2. "Forr: Groq is failing" (customers getting the fallback instead of the AI)

Every AI failure lands in one Sentry issue called "AI call failed: %s", tagged `component=groq`.

1. **Source:** *Alert on all issues in selected projects*. Pick **forr-backend**.
2. **Environment:** `production`.
3. **When:** *An event or issue activity is captured*.
4. **If** (qualifier **all**):
   - *Tagged event*: `component` **equals** `groq`
   - *Number of events*: **more than** `5` in **15 minutes**
5. **Then:** *Notify on preferred channel* → **Member** → yourself.
6. **Throttling:** 60 minutes. **Name:** "Forr: Groq is failing". Click **Create Alert**.

Use **Send Test Notification** on the Then block to check that the email arrives. For push
notifications on your phone, install the Sentry app and sign in. Your notification settings
decide email, app or both.

## Not yet

- **Readable frontend stack traces** need source maps uploaded at build time. That needs
  `withSentryConfig` and a Sentry auth token in Vercel. Do it if minified traces get in the way.
- **Performance tracing** is off (`traces_sample_rate=0`) to stay inside the free quota.
