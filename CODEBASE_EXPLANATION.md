# Forr: how the code is organised

A map of the repository as it is now (30 November 2026, during the frontend revamp). For what each page should do, read the Site Blueprint; for what comes next, read [forr-build-roadmap.md](forr-build-roadmap.md).

```
Forr/
├── .env.example          every setting, with how to generate the secrets
├── docker-compose.yml    Postgres 16 for local development
├── forr-build-roadmap.md the plan, phase by phase
├── backend/              FastAPI app (port 8000)
└── frontend/             Next.js app (port 3000)
```

## Backend (`backend/`)

How a customer message flows: a channel delivers it (Twilio webhook for WhatsApp, the Telegram poller for Telegram) → `services/inbox.py` stores it in a conversation → `services/agent.py` asks Groq for a reply using the business's products and knowledge → `services/messaging.py` sends the reply back on the same channel. If the customer wants to buy, the agent calls a tool and `services/checkout.py` prices the order from the database before `services/paystack.py` creates the payment link.

| Folder / file | What it holds |
| --- | --- |
| `run.py` | Starts the server with uvicorn |
| `app/main.py` | Creates the FastAPI app, CORS, the API routers under `/api/v1/`, and starts the Telegram poller |
| `app/config.py` | Every setting, read from the root `.env`. `SECRET_KEY` and `ENCRYPTION_KEY` are required |
| `app/database.py` | Async SQLAlchemy engine and sessions |
| `app/api/` | HTTP routes: `auth`, `users`, `businesses` (incl. channels, agent config, payout account), `products` (incl. file upload), `inbox`, `analytics`, `billing` (incl. the Paystack webhook), `notifications`, `search`, `webhooks` (Twilio). `deps.py` holds the login checks |
| `app/models/` | Database tables: user, business, product, conversation, message, notification, payment, subscription |
| `app/schemas/` | Request and response shapes (Pydantic) |
| `app/services/` | The work behind the routes: `agent` (AI replies), `checkout` (server-side order pricing), `inbox`, `messaging`, `telegram_poller`, `llm_parser` (reads product files), `paystack`, `notifications`, `email` |
| `app/core/` | Shared building blocks: `security` (passwords, login and verification tokens), `encryption` (channel credentials at rest), `webhook_security` (Paystack and Twilio signatures), `plans` (plan prices and conversation limits, the one source), `email` (verification emails) |
| `alembic/` | Database migrations. The only way tables are created or changed. Reads `DATABASE_URL` from `app/config.py` |
| `tests/` | `pytest` suite. `tests/integration/` needs `TEST_DATABASE_URL` |
| `scripts/manual_checks/` | Old hand-run scripts against a live server; not part of the tests |

## Frontend (`frontend/src/`)

The site is being rebuilt from the Site Blueprint. Every page in the blueprint exists; pages not yet built show a placeholder naming the build step that fills them in.

| Folder / file | What it holds |
| --- | --- |
| `app/layout.tsx`, `globals.css` | Root layout: fonts (Inter, Instrument Serif) and base styles |
| `app/(marketing)/` | Public site with navbar and footer: Home, Product pages, Industries, Resources and Help centre, Pricing, Why Forr, Contact, Terms, Privacy |
| `app/(auth)/` | Log in, Sign up, Verify email, Forgot password, Reset password |
| `app/onboarding/` | First-run setup after signup |
| `app/dashboard/` | The logged-in app. `layout.tsx` wraps every page in the app frame; `businesses/[id]/` holds the nine pages of one business (Overview, Inbox, Products, AI Agent, Channels, Orders, Analytics, Billing, Settings); also Account and Notifications |
| `app/pay/[reference]/` | Customer checkout and receipt (no login) |
| `app/admin/` | Admin pages (role check arrives in the Auth step) |
| `app/not-found.tsx` | The 404 page |
| `components/app/` | `AppFrame` (top bar, business switcher, sidebar) and `SearchBox` |
| `components/marketing/` | `SiteNav` and `SiteFooter` |
| `components/PagePlaceholder.tsx` | The placeholder used by pages not yet built |
| `lib/site.ts` | Navigation data: product pages, industries, plans, business tabs |
| `tailwind.config.js` | Design tokens (navy and coral palette). Older pages still use legacy token names mapped to the new colours |

Still from before the revamp: the Overview page (`dashboard/businesses/[id]/page.tsx`) with its old tabs, Inbox, Analytics, Notifications, Add business, the moved Billing and Account pages, and the auth pages. Each is rebuilt in its own build step.

`next.config.ts` forwards `/api/*` to the backend and redirects the old dashboard addresses (`/dashboard/profile`, `/settings`, `/faqs`, `/billing`) to their new places.
