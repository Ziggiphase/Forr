# 0001: Queue incoming messages in Postgres, run the worker inside the backend

Date: 30 November 2026 · Status: accepted · Roadmap: 13b

## Context
Channel webhooks (Telegram, WhatsApp) must answer fast: Twilio gives up after about 15 seconds
and Meta and Telegram retry slow or failed deliveries, which causes duplicate replies. The AI
call alone can take several seconds, so it can't run inside the webhook.

The first deployment must be free: Vercel (frontend), Render's free web service (backend) and
Neon (Postgres). Free tiers don't include Redis or a separate background-worker service.

## Decision
- Webhooks only record the incoming event in an `inbound_events` table and return 200.
- A unique key on (channel, external_id) - Telegram's `update_id`, WhatsApp's message ID -
  makes a repeated delivery a no-op.
- A worker claims pending events with `SELECT ... FOR UPDATE SKIP LOCKED`, runs the agent and
  sends the reply. Failed events are retried with a back-off and marked failed after a few tries.
- The worker runs as a background task inside the backend process (`WORKER_IN_PROCESS=true`).
  The same code runs as a separate process with `python -m app.worker` when the host allows it.

## Consequences
- No new infrastructure; the queue is backed up with the database.
- `SKIP LOCKED` lets several workers run safely later.
- Throughput is limited by Postgres polling (about one check a second), which is far more than
  a young product needs. Move to Redis/arq if that ever stops being true.
