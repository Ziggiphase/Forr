# Forr — Build Roadmap

**How this works:** Each phase has a goal, concrete steps, and a "confirm before moving on" checklist. Don't start the next phase until the current one is fully checked off. That's the whole point of working this way with an AI coding assistant — small, verified increments instead of one giant prompt that quietly breaks something in the middle.

## Where things stand (30 Nov 2026)

Each item below was checked against the code, not by running the app. Key: `[x]` done · `[~]` partly done · `[ ]` not done. A **Status** note under an item says what's missing and which step of Phase 12 fixes it.

| Phase | State |
|---|---|
| 0 — Foundation | Done (hosting moved to 13a, now live) |
| 1 — User accounts | Done; the email-verification token needs fixing |
| 2 — Dashboard shell | Done; the AI status indicator is a placeholder |
| 3 — Business registration | Done |
| 4 — Catalogue | 4a and 4b done; 4c done except images |
| 5 — Messaging | Telegram and WhatsApp done; Instagram/Facebook not started |
| 6 — Knowledge base & agent | Done, but only 3 fixed facts and no conversation memory |
| 7 — Token tracking | Done |
| 8 — Inbox & Agent Mode | Done, except a business-wide Agent Mode switch |
| 9 — Analytics | 9a done; 9b waits on 10b |
| 10 — Billing | Mostly done; no renewal, and the payment webhook isn't verified |
| 10b — B2C checkout | Built early without the decision being made; payments never get marked as paid |
| 11 — Finish the shell | Mostly done |
| 12 — Stabilise | 12a, 12b, 12c, 12e done (two items partly); 12d absorbed into the frontend revamp |
| 13 — Production-ready | New phase, after 12: deploy, message queue, money and data fixes, CI, Paystack Subscriptions, safer auth, agent tests, monitoring |

**Next up: the frontend revamp (Site Blueprint build steps, which also finish 12d), then Phase 13 (13a → 13h).**

**Design system note:** once you have a locked design system (`DESIGN.md` + a reference implementation like `code.html`), attach both to *every* UI-related task you give Antigravity — Phase 8's Inbox, Phase 9's analytics dashboard, Phase 11's shell polish, any restyle. The roadmap's checklist items describe *what* to build, not the actual colors/tokens/components — those live only in the design files, and starting a task from the roadmap text alone (without re-attaching them) is what caused the styling regression once already.

**Assumptions I made** (say so if any are wrong, and I'll adjust the map):
- You're building a web app (dashboard + business pages), since your notes describe a "webpage" and "dashboard."
- You'll build this mostly yourself with an AI coding assistant (Claude Code, Cursor, etc.), given the "AI slop" concern — each phase is sized to be one clean, reviewable session with a tool like that.
- Where your notes list several integration channels or file formats at once, I'm recommending you get ONE working end-to-end before adding the rest. Trying to build all four channels or all six file types simultaneously is a common way projects like this stall.
- Phases 0 and 11 aren't in your notes — I added them because nothing else works reliably without Phase 0, and nothing is really "done" without Phase 11. Every other phase follows your notes' own order.

---

## Using This Map With Google Antigravity

Same phase-by-phase, confirm-before-moving-on structure — only *how* you drive each phase changes if you use Antigravity (Google's agent-first IDE, built around Gemini models) instead of a chat-based coding assistant:

- **One phase = one task.** Antigravity's Manager view lets you <cite index="1-1">run several agents at once, each working asynchronously in its own workspace</cite> — give it one phase at a time as its own task, the same discipline as one phase per chat session, just enforced through separate tasks instead.
- **Use Planning Mode as your scope check.** Before it touches code, <cite index="7-1">the agent first produces a to-do list and a plan for you to review</cite>. Check that plan against the phase's steps in this map before letting it run — if it's quietly added scope you didn't ask for, that's exactly where slop creeps back in even with a strong tool.
- **Let its Artifacts be your confirmation evidence.** Antigravity <cite index="1-1">leaves behind an inspectable record of what an agent did — plans, task lists, screenshots, and browser recordings — rather than just low-level logs</cite>. Ask it to demonstrate each "✅ Confirm before moving on" line inside the browser rather than just reporting "done"; the recording is your proof, not its word.
- **Keep permission gates tight early on.** You can <cite index="5-1">restrict, per task, what an agent may run on its own versus what needs your approval first</cite>. Start conservative — ask-before-running — especially around Phase 1's auth, Phase 4's database writes, and Phase 10's payments; loosen only once you trust what it's producing.
- **Still paste in your Phase 0 spec doc** at the start of every task so context doesn't drift between phases — the same reason it mattered with a chat assistant.

---

## Phase 0 — Foundation (before any feature work) *[added]*

**Goal:** By the end of this phase, Antigravity has a real empty project to build on and a real spec to read — not a blank chat with no context.

**0.1 — Install Google Antigravity**
- [x] Download it for your OS from Google's Antigravity site and install it (it's VS Code–based, so it'll feel familiar).
- [x] Sign in with a Google account so it can use Gemini.

**0.2 — Create a GitHub account and one empty repo**
- [x] Sign up at github.com if you don't already have an account.
- [x] Create a single new, empty repository (e.g. `forr`). This is where everything Antigravity builds will live, and gives you a rollback point after every confirmed phase.
  - **Status:** Repo: `github.com/Ziggiphase/Forr`.

**0.3 — Lock your stack (recommended default, so you're not stuck deciding)**
- [x] Backend: **FastAPI** (Python) — closest to your existing ML background, and it'll handle the AI-agent calls in Phase 6 naturally.
- [x] Frontend: **Next.js** (React) — the most common modern choice, and the one AI coding tools have the deepest training exposure to, which shows up in output quality.
- [x] Database: **Postgres**.
- [x] Write these three down — this is the first line of your spec doc in 0.5.

**0.4 — Pick one hosting account (don't compare — just pick)**
- [ ] Sign up for **Railway** or **Render**. Either can host your frontend, backend, and Postgres database under one dashboard, which matters a lot when you're solo.
  - **Status:** Not done yet. Needed before Telegram can move to webhooks and before WhatsApp works without ngrok. Now part of 13a.

**0.5 — Write your spec doc**
- [x] Copy this roadmap into a doc — a `SPEC.md` in your new repo, or a Google Doc — and add your 0.3 stack decision to the top. This is what you paste into every Antigravity task from now on so it isn't guessing conventions each session.
  - **Status:** `SPEC.md` exists, but it holds an older copy of this roadmap. Fix in 12e.

**0.6 — Give Antigravity its first task**
- [x] Point it at your empty repo and ask for exactly one thing: scaffold the empty project — Next.js frontend, FastAPI backend, connected to Postgres. Nothing else yet.
- [x] Read the plan it proposes (Planning Mode) before letting it run — it should match this one task, no more.
- [x] Let it run, then check its Artifacts (recording/screenshots) to see what it actually did.

**✅ Confirm before moving on:** the scaffolded project runs (locally or in Antigravity's preview), it's pushed to your GitHub repo, and your spec doc exists with the stack decision written down. Only then open a new task for Phase 1.

---

## Phase 1 — User Accounts *(from your notes)*

**Goal:** A business owner can create an account and log in.

- [x] Data model with the fields from your notes: Name, Email, NIN, Password, Date of Birth, Nationality, Gender, State, Address, Phone Number.
  - Hash passwords (bcrypt or argon2) — never store them plain.
  - Real NIN verification against NIMC needs a third-party KYC provider. I'd store it unverified for now and treat verification as a separate later task, not a signup blocker.
- [x] Signup and login screens wired to that model.
- [x] Decide whether email verification gates an active account (recommended).
  - **Status:** Login is blocked until the email is verified. But the verification link uses the user's database ID as its token. Fix in 12a.

**✅ Confirm before moving on:** sign up, log out, log back in, and see every stored field in your database exactly as entered.

---

## Phase 2 — Dashboard Shell *(from your notes)*

**Goal:** The logged-in home page exists with all the navigation your notes call for, even if most sections are placeholders.

- [~] Build the dashboard with nav for: Businesses, Profile, FAQs, Settings, Notifications, Search, AI (status indicator), and Total Token Used.
  - **Status:** Every route exists (Search is a bar in the header; Billing was added in Phase 10). The AI status indicator is a hardcoded "○ AI Offline" label. Fix in 12d.
- [x] Every nav item routes to a real (even if empty) page.

**✅ Confirm before moving on:** every nav item works, and the logged-in user's info is visible somewhere.

---

## Phase 3 — Business Registration *(from your notes)*

**Goal:** An owner can register a business.

- [x] "Businesses" page: list of registered businesses (empty state at first) + "Create your business" button.
- [x] "Create your business" form, per your notes: Business Name, Type, Description, Integration Type — a **multi-select** of Facebook, WhatsApp, Instagram, Telegram (an owner can pick more than one channel at once), Business Address, Size, and Service Mode (physical-only / online-remote-only / both).
- [x] On submit, save and route to that business's own page.

**✅ Confirm before moving on:** create a business, see it in the list, and reopen its page.

---

## Phase 4 — Catalogue / Products *(from your notes, refined)*

**Goal:** One editable product table that a business can fill manually, via upload, or both — nothing goes live until the owner reviews and confirms it.

**4a — Manual table only**
- [x] Build the catalogue as an editable table: columns like product name, price, description, quantity/stock, category (adjust to what your businesses actually sell — lock this down now, since the upload parsers in 4b need to match it). Manual add/edit/delete, row by row. This table is the single source of truth no matter how a row gets into it.
- [x] Confirm before moving to 4b: add, edit, and delete a product manually, refresh, and see it persist.

**4b — CSV/Excel upload into the same table**
- [x] Add file upload for CSV/Excel (via pandas) — these map onto rows and columns most cleanly.
  - **Status:** Built with `csv` + `openpyxl` rather than pandas. The upload box accepts `.xls`, but the backend only reads `.xlsx`. Fix in 12b.
- [x] Parsed rows land in that SAME table as drafts, never auto-published. The owner reviews, edits, and explicitly confirms before a row counts as a live catalogue entry.
- [x] Confirm before moving to 4c: upload one CSV, see the parsed rows appear as editable drafts, edit one, confirm it, and check it now looks identical to a manually-added row.

**4c — Remaining formats, one at a time**
- [~] Once CSV/Excel are reliable, add PDF (pdfplumber or PyMuPDF), Word/docx (python-docx), and images (OCR via pytesseract, or a vision-capable model) — one format per task, not all at once.
  - **Status:** PDF and Word are done (text is extracted, then the LLM parser turns it into draft rows). Images/OCR not started.

**✅ Confirm before moving on to Phase 5:** every format you've added produces rows that land as editable drafts in the same table, and nothing is live until you've explicitly confirmed it.

---

## Phase 5 — Messaging Integrations *(from your notes, refined)*

**Goal:** The business is actually reachable on the channel(s) it registered for. Not every channel connects the same way, so this splits into three tasks instead of one.

**5a — Telegram (done)**
- [x] Each business stores its *own* bot token (from that business's own `@BotFather` bot) — not one shared token for the whole platform.
- [x] Use polling, not a webhook, for now — a webhook needs a public HTTPS URL, which doesn't exist until Phase 0's deferred hosting decision is actually acted on. Switch to a webhook after deploying.
  - **Status:** Still polling. Switch to a webhook in 13a.
- [x] Store the bot token as a secret (env var for now, encrypted column later) — never committed to git, never logged in plain text.
  - **Status:** Stored in an encrypted column (`encrypted_telegram_token`).
- [x] Build "modify integration / add more integrations," and its reverse — disconnect/cancel a connected channel — in Settings.
  - **Status:** Connect/disconnect lives in each business page's Settings tab, not the global Settings page.

**✅ Confirm 5a before moving on:** message your test bot yourself as a real customer would, confirm it lands in the backend tied to the correct business, then disconnect it and confirm messages stop arriving.

**5b — WhatsApp (build this now, via Twilio's free Sandbox)**
- [x] Testing uses Twilio's WhatsApp Sandbox — no WhatsApp Business Account needed at this stage. Store the Account SID and Auth Token as secrets (env vars), same rule as the Telegram bot token: never hardcoded, never committed to git. Also add a `twilio_phone_number` field to the Business model — populate it with the sandbox number for every business for now, but have the send logic read from this field rather than a hardcoded constant, so moving a business to its own dedicated number later is a data change, not a code change.
  - **Status:** SID and auth token are stored encrypted per business, and send logic reads `twilio_phone_number`. The incoming webhook doesn't check Twilio's signature. Fix in 12a.
- [x] Unlike Telegram, WhatsApp has no polling option — Twilio only delivers incoming messages via a webhook, so a public URL is required even just to test. Use ngrok for this: claim your free static/dev domain in the ngrok dashboard once, and always start ngrok pointed at *that* domain (not the default random one) so the URL doesn't change between sessions.
- [x] Set that ngrok URL (plus your webhook route) as the Sandbox's "When a message comes in" address in the Twilio Console.
- [x] Reuse the same "modify integration / add more integrations" and disconnect/cancel pattern built for Telegram, so this lives in the same Settings screen.

**✅ Confirm 5b before moving on:** message the Twilio sandbox number from your own (joined) WhatsApp, confirm it lands in the backend tied to the correct business, then disconnect and confirm messages stop arriving. Note: a real business's own WhatsApp number (not the shared sandbox) is a separate, later step — through Meta's Embedded Signup or a BSP — not needed until you're onboarding real businesses.

**5c — Instagram, Facebook (later — not this session)**
- [ ] These two go through Meta with the same OAuth-style "log in and grant access" pattern as WhatsApp's Embedded Signup — the owner authenticates and authorizes, they don't hand you a token to type in.
- [ ] The Business record will need to store this OAuth-granted access token + account IDs, a different shape of credential than Telegram's plain bot token or WhatsApp's Account SID/Auth Token pair — worth keeping in mind for the schema now, even though you're not building this part yet.

**✅ Confirm before moving on to Phase 6:** 5a and 5b together are enough to proceed — 5c doesn't block anything downstream and can be picked up whenever you're ready to onboard Instagram/Facebook businesses.

---

## Phase 6 — Knowledge Base & Agent Behavior *(from your notes, refined)*

**Goal:** The AI agent has the business-specific facts and tone it needs to respond well. Split into two tasks — the first is plain data, the second is where real AI behavior starts.

**6a — Knowledge base + tone config (build first, no AI involved yet)**
- [~] Structured key-value fields per your notes: delivery fee, plus whatever else an owner wants to set (return policy, business hours, etc.).
  - **Status:** Only three fixed fields exist (delivery fee, return policy, business hours). Owners can't add their own, and the agent only reads those three. See *After Phase 13*.
- [x] A separate free-text "how to respond / general chat tone" field.

**✅ Confirm 6a before moving on:** save some values, reload the page, and see them persist correctly. Nothing agent-related yet — this is just data.

**6b — Wire it into the actual agent**
- [x] **Model confirmed:** `openai/gpt-oss-120b` on GroqCloud (Llama models were deprecated by Groq mid-2026; this is the replacement). Open-weight (Apache 2.0), supports tool/function calling natively — Phase 8c's `escalate_to_human` design is workable as-is.
  - **Status:** `agent.py` still has a fallback to the deprecated `llama3-8b-8192`. Remove in 12b.
- [x] Wire the catalogue (Phase 4) and knowledge base (6a) into the agent's context. Direct prompt injection is fine while catalogues are small; flag to Antigravity that this should be swappable for retrieval (embeddings + a vector store) later, not hardcoded assuming everything always fits in context.
  - **Status:** Only *active* products are injected. The agent sees only the latest customer message, not the conversation so far. Fix in 12b.
- [x] Explicitly require the agent to say it doesn't know rather than invent a product, price, or policy that isn't in the data — state this in the plan, don't assume it happens on its own.
  - **Status:** Done through `escalate_to_human`, but the customer gets no reply at all when it escalates. Fix in 12b.
- [ ] Check Groq's current free-tier rate limits (requests/tokens per minute and per day) on your own console.groq.com dashboard once signed up — these numbers shift between models and over time, so treat any number you read elsewhere as approximate and verify live.
  - **Status:** Can't tell from the code. Tick this yourself once you've checked.

**✅ Confirm 6b before moving on:** chat with it as a test customer. Ask about a real product (should be accurate), ask the delivery fee (should match what you set), and ask about something *not* in your catalogue (should say it doesn't know, not make something up).

---

## Phase 7 — Token Usage Tracking *(from your notes)*

**Goal:** Visibility into how much AI usage a business is consuming.

- [x] Log token usage (prompt + completion) on every agent call — Groq returns this in a `usage` object on the response for standard calls. If responses are streamed, usage has historically appeared under `x_groq.usage` on the final chunk instead of the standard location — check which applies to your actual implementation rather than assuming.
  - **Status:** Total tokens are saved on each AI message and added to the business total (non-streamed `usage`).
- [x] Surface "Total token used" on the dashboard (the Phase 2 placeholder) with the real number.

**✅ Confirm before moving on:** send a few test messages and confirm the count matches your LLM provider's own usage dashboard.

---

## Phase 8 — AI Agent Mode & Inbox *(from your notes, expanded)*

**Goal:** "AI Agent mode" turns out to need a real interface, not just a toggle — an Inbox where the owner can see conversations and take over when needed. Split into three tasks.

**8a — Inbox UI (view only, no handoff logic yet)**
- [x] One unified conversation list, not separate tabs per channel — every conversation from every connected channel sorted together by most recent activity, with a small channel icon (WhatsApp/Telegram) on each row so the channel is still obvious at a glance. A channel filter on top is fine as a secondary option, but unified is the default view.
  - **Status:** The filter button in the list header does nothing yet. Fix in 12d.
- [x] Customer identification differs by channel — show whatever's actually available rather than forcing one consistent field: Telegram gives you the customer's real name/username automatically; WhatsApp (via the Twilio sandbox) only gives a phone number unless the customer states their name in conversation. Don't fake a "name" field for WhatsApp customers who haven't given one.
- [x] No cross-channel customer merging — a WhatsApp number and a Telegram user ID have no shared identifier, so there's no reliable way to know if they're the same real person. Every (channel + customer identifier) combination is its own separate conversation thread. A unified customer profile across channels is a deliberate later feature, not something to build here.
- [x] Each conversation row needs a clear status, not just a channel icon — e.g. AI handling it / needs you / you're handling it manually. This is what actually makes the Inbox useful day to day, since 8c introduces AI-handled and handed-off conversations and the owner needs to know where their attention is needed without opening every thread.
  - **Status:** Conversations waiting for 👍/👎 (`resolved_pending_feedback`) show as "Manual". Fix in 12b.
- [x] Click into a conversation to see the full message history. The open conversation should poll for new messages on a short interval (~5s) and append them automatically, no manual refresh. Every other conversation in the list polls on a longer interval (~10–15s); when a new message arrives for one that isn't open, mark it unread (bold name + dot/count) and bump it to the top by recency. Flag to Antigravity that this should be swappable for WebSockets later — don't hardcode assuming polling is permanent.
  - **Status:** Open thread polls every 5s, the list every 10s.
- [x] Unread activity is a separate signal from the handling-status badge, not the same thing — a fully AI-handled conversation can still have unread activity you haven't glanced at. Don't conflate the two.
- [x] Channel badge gets its own visual identity, distinct from the status badge — bold text with a soft channel-tinted background (e.g. muted green for WhatsApp, muted blue for Telegram), not the same neutral grey pill as the status badge.
- [x] Confirm the list-and-thread layout stacks on mobile (list only, or thread only — never both side by side) rather than assuming responsiveness happens automatically from a restyle.

**✅ Confirm 8a before moving on:** your real Phase 5 test conversations (Telegram and WhatsApp) show up together in one list, sorted by recency, each with the correct channel icon, correct customer identifier (name for Telegram, number for WhatsApp), and correct status — not just the right messages in the right order.

**8b — Manual reply from the Inbox**
- [x] Owner can type and send a reply directly from the Inbox for a conversation, and it actually delivers on the right channel (WhatsApp or Telegram) tied to that business — reusing Phase 5's send logic, not a separate path.
- [x] Watch for duplicates against 8a's polling: if a sent reply is added to the thread immediately and the next poll re-fetches the full history, the same message can appear twice unless the code explicitly avoids re-adding something it already has locally.
- [x] Label manual replies as sent by the owner, not the AI — the thread already shows "AI Assistant" under bot replies; a human reply needs the equivalent (e.g. "You" or the owner's name), not blank or mislabeled. This matters for the Inbox's supervision purpose — being able to tell afterward whether the AI or a human actually answered.

**✅ Confirm 8b before moving on:** send a manual reply from the Inbox and see it arrive on your own test phone/Telegram, exactly like a normal message from that business. Watch the thread through the next poll cycle to confirm it doesn't duplicate, and confirm it's labeled as sent by you, not the AI.

**8c — Handoff trigger**
- [~] Two triggers, as decided: the owner manually turns Agent Mode off, or the agent itself can't answer.
  - **Status:** "Agent can't answer" works. "Agent Mode off" exists only per conversation (take over / hand back); there's no switch for the whole business. Fix in 12b.
- [x] For "agent can't answer": don't try to detect this by scanning the AI's own reply text for uncertainty afterward — give the model a structured way to signal it directly instead. Define an `escalate_to_human`-style tool/function the model can call in place of a normal reply, and instruct it explicitly (in the system prompt from Phase 6b) to call that tool rather than guess when the catalogue and knowledge base don't cover the question. This depends on the Phase 6b model choice supporting tool/function calling — worth checking that's settled.
- [x] Either trigger must flip that conversation's status badge (from 8a) to "Needs You" — not just silently stop the AI from responding. Without a visible status change, a customer is left hanging with no signal to the owner that anyone needs to step in.
- [x] A business owner should also be able to manually take over an AI-handled conversation from the Inbox at any time, not just have handoff be AI-triggered.

**✅ Confirm 8c before moving on:** turn Agent Mode off and confirm the conversation goes to the Inbox for manual handling with a visible status change. Then, with Agent Mode on, ask it several questions *outside* your catalogue/knowledge base — deliberately adversarial (e.g. return policy, a product you don't carry, payment plans, something plainly off-topic) — and confirm it escalates every time instead of inventing an answer, and updates the status badge each time. Also check it doesn't over-escalate on easy, clearly-answerable questions. Then test manually taking over a live AI conversation yourself and confirm the AI stops replying to it.

---

## Phase 9 — Analytics Dashboard *(from your notes, refined)*

**Goal:** An owner can see how their AI agent and business are performing in aggregate — distinct from the Inbox's raw conversation view. Split into two tasks: some of what you want depends on Phase 10 (payments), which doesn't exist yet.

**9a — build now**
- [x] Headline row: two standalone single-number cards side by side — Total Conversations, Escalation Rate.
- [x] Activity chart: Unique Customers vs. Total Chats, both lines on one chart, bucketed by day — meaningful next to each other, not as separate widgets (a high chat count with few unique customers means repeat questions, not growing reach).
- [x] Response Time card: AI average next to Manual average in the same card, since the comparison is the actual insight.
- [x] Token Spend Over Time chart, bucketed by day.
- [x] Satisfaction card: good feedback vs. complaints, shown as a simple split. Requires a small new feature first — add an explicit "Was this helpful? 👍 👎" prompt the AI sends when a conversation seems resolved. Don't infer sentiment from message text; get a direct signal, same lesson as 8c's escalation design.
  - **Status:** Works through a `mark_resolved` tool plus a 👍/👎 reply. Bug: any other reply leaves the conversation stuck, and the AI never answers that customer again. Fix in 12b.
- [x] One date-range selector (Today / 7 days / 30 days) above everything, controlling every widget at once.
- [ ] Attach `DESIGN.md` and `code.html` to this task, same as every UI phase — don't let this be another styling regression.
  - **Status:** Neither file is in the project folder. Find them before 12d.

**✅ Confirm 9a before moving on:** numbers update after a real test conversation and reflect actual data, not placeholders. Also test the feedback prompt itself — tap both thumbs up and down and confirm the satisfaction card reflects it.

**9b — once the B2C checkout flow (Phase 10b) exists**
- [ ] Add Conversion Rate to the headline row: unique paying customers ÷ unique chatting customers.
- [ ] Sales Over Time chart with a day/week/month toggle on the *same* chart, not three separate charts.
- [ ] Drill-down list (not a dashboard tile): customers who enquired repeatedly without paying, with their count — reachable by clicking into the Conversion Rate card, not sitting on the main dashboard face.

**✅ Confirm 9b before moving on:** make a real test purchase through the B2C checkout flow, confirm it shows up correctly in both the conversion rate and the sales chart, and confirm the drill-down list only shows customers who genuinely didn't pay.

---

## Phase 10 — Payments & Billing *(from your notes)*

**Goal:** Forr can charge businesses for using the platform. This is B2B only — Forr charging businesses their subscription, using Forr's own Paystack keys. End-customers paying businesses for products is a separate flow, out of scope here (see Phase 10b).

- [x] Build Paystack now, not Stripe — Nigeria isn't a Stripe-supported country for opening a merchant account, so Stripe isn't actually usable until Forr has a foreign entity in a supported country (US/UK, etc.), which is a "when we go global" step, not a "now" one. Paystack already covers Ghana, Kenya, South Africa, and Côte d'Ivoire too, so this isn't purely Nigeria-only reach in the meantime.
- [ ] Revisit Stripe once a foreign entity actually exists as part of scaling — add it alongside Paystack at that point, not instead of it.
- [~] Billing model decided: standard monthly subscription per tier, with an automatic upgrade to the next tier when a business crosses its plan's conversation limit — not smooth per-token metering. "One conversation" = one distinct (channel + customer identifier) thread, reusing Phase 8a's existing conversation definition, not a new counting mechanism.
  - **Status:** Tiers exist (Free 50 / Pro 500 / Premium 5,000 conversations). Paying buys a one-off 30-day period, and nothing renews or expires it when `current_period_end` passes (fix in 13e). Tier limits are written in three places. Fix in 12c.
- [x] When a business crosses its limit: pause the AI agent for that business (don't auto-upgrade or auto-charge), and send the owner a notification explaining why. The owner must actively opt in to upgrade before service resumes — no silent charges.
  - **Status:** Pauses and notifies. But after upgrading, conversations already paused stay paused until flipped by hand, and the email is re-sent for every new conversation past the limit. Fix both in 12b.
- [x] This is a third reason Agent Mode can go quiet, alongside Phase 8c's owner-off and agent-escalation triggers — and it needs to look different in the Inbox, not reuse the "Needs You" badge, since the owner's required action is completely different ("upgrade your plan" vs. "answer this customer"). This touches Phase 8's already-built status logic, not just new Phase 10 code.
- [x] The notification itself needs to exist before this can work, and "Notifications" is currently unbuilt (sitting in Phase 11). Build a minimal version now — a transactional email to the owner's Phase 1 address is enough — rather than pulling all of Phase 11 forward early.
  - **Status:** Email plus an in-app notification.
- [x] API access for businesses is a planned future tier, not part of this build — don't let it creep into scope now.
  - **Status:** Kept out of scope, as planned.
- [~] Build a dedicated Billing page, linked from a new top-level "Billing" item in the main sidebar nav (not nested under Settings): a current-plan section (tier, price, usage this cycle as a progress indicator); all available tiers with price, conversation limit, and a switch button — upgrade and downgrade both handled through Paystack from this page; and a prominent banner state for when the business is paused for exceeding its limit, with the upgrade action front and center. The Inbox's "Paused — Limit Reached" status badge should link directly to this page.
  - **Status:** Page, usage bar, tiers, paused banner and the Inbox badge link are all done. Downgrade only goes to Free. The Paystack webhook that confirms upgrades doesn't check Paystack's signature. Fix in 12a.

**✅ Confirm before moving on:** subscribe a test business through Paystack's test mode and confirm it's active in your own database, not just Paystack's dashboard. Push that business to its conversation limit and confirm the AI actually pauses, with a distinct "Paused — Limit Reached" status in the Inbox (not the same badge as "Needs You") that links to the Billing page. Confirm the notification email genuinely arrives. Confirm opting in on the Billing page calls Paystack's plan-change API, moves the business to the next tier, and resumes AI service. Then confirm the reverse: if you don't opt in, the pause stays in effect rather than silently auto-resuming. Also confirm downgrading works, not just upgrading.

---

## Phase 10b — B2C Checkout Flow *[new scope, deferred]*

**Goal:** End-customers paying businesses for products directly through a chat conversation. This surfaced during the Phase 9 dashboard discussion (conversion tracking, sales metrics) but isn't part of your original notes and is a real architecture decision, not a small add-on — don't build this until it's been deliberately scoped on its own.

- [~] Open decision: **marketplace model** (Forr collects payment through its own Paystack account via Subaccounts/split payments, then pays out to the business minus a platform fee — carries real compliance weight since Forr would be holding other people's money) vs. **per-business keys** (each business connects their own Paystack account, same credential-storage pattern as Telegram's bot token or WhatsApp's Account SID — simpler for Forr, but every business needs their own working Paystack account before they can sell anything). Decide deliberately when you actually get here.
  - **Status:** Never decided on paper, but the code already follows the marketplace model: businesses enter bank details, Forr creates a Paystack subaccount, and the AI sends split-payment links. Decide deliberately whether to keep it (see *After Phase 13*).
- [x] Whichever model is chosen, tag every payment record with the customer and conversation it came from — Phase 9b's conversion tracking (enquired vs. paid) can't be computed later if this link isn't captured at the time the payment happens.
  - **Status:** Payments store their conversation and customer. But the webhook never marks these payments as paid (they stay `pending`; fix in 12b), and the AI picks the amount itself (fix in 12a).

**✅ Confirm before moving on:** a real test purchase completes end-to-end through a chat conversation, the money lands in the right place under whichever model was chosen, and the payment record is correctly linked to its customer and conversation.

---

## Phase 11 — Finish the Shell *[added]*

**Goal:** The placeholders from Phase 2 become real before you call this launch-ready.

- [~] Build out FAQs, Settings, Notifications, and Search properly — easy to leave stubbed once the AI features feel "done," but owners will notice.
  - **Status:** All four exist and work: FAQs (static), Settings (profile edit + links to business settings), Notifications (in-app list, mark read), Search (header bar across businesses, products and conversations). The Profile page is read-only, and the AI status label is still a stub. Fix in 12d.

**✅ Confirm before moving on:** every nav item from Phase 2 is fully functional, not a stub.

---

## Phase 12 — Stabilise What's Built *[new, Nov 2026]*

**Goal:** Phases 1–11 were built quickly, partly through one-off patch scripts. Before adding anything new, close the security holes, fix the bugs found in review, and clean up, so the codebase is safe to deploy and easy to keep building on. Same rule as every other phase: one sub-step per task, and confirm before moving on.

**Ground rule for every task from here:** the coding assistant edits files directly. No `scratch*.py` / `.ps1` scripts that rewrite files by find-and-replace, which is where the clutter and the broken `"""` escapes came from.

**12a — Security (do first)**
- [x] **Paystack webhook** (`api/billing.py`): check the `x-paystack-signature` header (an HMAC-SHA512 of the *raw* request body made with `PAYSTACK_SECRET_KEY`) and reject anything that doesn't match. Right now anyone can POST a fake `charge.success` and upgrade any business for free.
- [x] **Twilio webhook** (`api/webhooks.py`): check `X-Twilio-Signature` with Twilio's `RequestValidator` and the business's decrypted auth token. Build the URL being checked from a new `PUBLIC_BASE_URL` env var (your ngrok domain), not from `request.url`. The localhost-vs-ngrok mismatch is why this was skipped before.
- [x] **JWT secret** (`core/security.py`): the code looks up `settings.secret_key` (lowercase), which doesn't exist, so every token is signed with the hardcoded fallback that's committed to git. Read `settings.SECRET_KEY`, delete the fallback, and put a freshly generated secret in `.env`.
- [x] **Email verification token** (`api/auth.py`): the link uses the user's ID as the token. Replace it with a signed token that expires (e.g. a JWT with `purpose: "verify"` and a 24h expiry).
- [x] **Checkout amount** (`services/agent.py`): the AI decides `amount_ngn` itself, so a customer could talk it into a lower price. Change the `generate_payment_link` tool to take product ID(s) and quantity, and work out the total on the server from the catalogue.

**✅ Confirm 12a before moving on:** a `curl` POST to each webhook with no signature or a wrong one gets rejected. A real Paystack test-mode payment still upgrades the business. Sandbox WhatsApp messages still arrive. Old login tokens stop working and a fresh login works. A verification link works once and stops working after it expires. Asking the AI for a discount doesn't change the checkout amount.

**12b — Agent, inbox and billing bugs**
- [x] **Conversation memory:** pass the last 10–20 messages of the conversation to Groq along with the new one. Today each reply only sees the latest message.
- [x] **Feedback dead end:** if a customer replies with anything other than 👍/👎 while the conversation is `resolved_pending_feedback`, the AI never replies to them again. Treat any other reply as a new question: set the status back to `ai_handling` and answer it.
- [x] Save the 👍/👎 reply and the "Thank you for your feedback!" message to the message history, so they show up in the Inbox.
- [x] Give `resolved_pending_feedback` its own Inbox label (e.g. "Awaiting feedback") instead of showing "Manual".
- [x] **Escalation:** when the agent calls `escalate_to_human`, send the customer a short holding message (e.g. "Let me get someone from the team to help with that"). Right now they hear nothing.
- [x] **Business-wide Agent Mode switch** (the missing half of 8c): one on/off toggle per business. When it's off, every new message goes to "Needs You" / manual.
- [x] **Resume after upgrade:** when the Paystack webhook confirms an upgrade, move that business's `limit_reached` conversations back to `ai_handling`.
- [x] **Limit email:** send the "limit reached" email once per billing period, not again for every new conversation past the limit.
- [~] **B2C payments:** handle `charge.success` / failed events for checkout links in the Paystack webhook and update the `payments` row. Today they stay `pending` forever, which also blocks 9b.
  **Status:** success events mark checkout payments paid; failed payments are not handled yet (Paystack sends few failure webhooks, so the Receipt page should verify with Paystack instead). Carried into the revamp's Checkout step.
- [x] **WhatsApp replies:** XML-escape the reply text before putting it inside `<Message>`. An `&` or `<` in a reply currently breaks the response.
- [x] **Uploads:** parse `.xls` or stop accepting it (the upload box allows it; the backend rejects it).
- [x] Remove the dead `llama3-8b-8192` fallback in `agent.py`.

**✅ Confirm 12b before moving on:** in a real Telegram chat, ask about a product and then send "how much is it?". The answer should use the first message. Say "thanks", get the 👍/👎 prompt, reply with a new question instead, and confirm the AI answers. Ask something off-catalogue and confirm the customer gets the holding message and the Inbox shows "Needs You". Turn the business-wide Agent Mode off and confirm the AI stays quiet. Push a test business past its limit, upgrade in Paystack test mode, and confirm the AI resumes without flipping anything by hand. Pay one checkout link in test mode and confirm its row says `success`. A WhatsApp reply containing `&` arrives intact.

**12c — Housekeeping (no behaviour change)**
- [x] Delete `scratch*.py`, `scratch*.ps1`, `fix.py`, `write_billing.py` and `append_ifosiwewe.py` (root), and `backend/scratch*.py`. Add `scratch*` to `.gitignore`.
- [~] Move `backend/test_*.py` into `backend/tests/` and make them run with `pytest`.
  **Status:** moved to `backend/scripts/manual_checks/` as hand-run scripts (they need a live server and real keys), so `pytest` no longer trips over them. Rewriting the useful ones as real tests is still open.
- [x] **One `.env`:** there's a root `.env` (read by `config.py`) and a `backend/.env` (read through `os.getenv`). Put every setting in `Settings` in `config.py`, read it from one file, and make `.env.example` list every key with empty values: `DATABASE_URL`, `SECRET_KEY`, `DEBUG`, `GROQ_API_KEY`, `PAYSTACK_SECRET_KEY`, `PAYSTACK_PUBLIC_KEY`, `SMTP_USER`, `SMTP_PASS`, `ENCRYPTION_KEY`, `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `PUBLIC_BASE_URL`.
- [x] Remove `Base.metadata.create_all` from startup in `main.py`, so Alembic is the only thing that changes the database.
- [x] **One source of truth for tier limits:** they're currently written separately in `agent.py`, `Business.conversation_limit` and billing's `TIERS`.
- [x] The products API uses `get_current_user`; switch to `get_current_active_user`, like every other route.

**✅ Confirm 12c before moving on:** from a fresh clone, fill in `.env` from `.env.example`, then run `docker-compose up -d` and `alembic upgrade head`, start the backend and the frontend, and confirm everything works as before. `pytest` passes.

**12d — Frontend refactor** *(absorbed into the frontend revamp: the Site Blueprint's build steps finish these items, on branch `revamp/skeleton` onwards)*
- [ ] Split `dashboard/businesses/[id]/page.tsx` (881 lines; Catalogue, Agent, Payments and Settings tabs all in one file) into separate routes or components.
- [ ] Replace the inline `style={{…}}` objects (dashboard layout, business page, billing page) with the design system's Tailwind tokens.
- [x] Make the header's AI status indicator real instead of the hardcoded "○ AI Offline".
  **Status:** the placeholder is gone: the new app frame (revamp skeleton) has no fake status. A real agent status belongs on the Overview page.
- [ ] Wire the Inbox filter button to a channel filter, or remove it.
- [x] Choose one place for editing the profile. Today the Profile page is read-only and editing lives in Settings.
  **Status:** one Account page (`/dashboard/account`); `/dashboard/profile` and `/dashboard/settings` redirect to it.
- [ ] Add one shared API helper (attach the token, log out on 401) instead of repeating `Cookies.get("access_token")` in every page.

**✅ Confirm 12d before moving on:** every page works exactly as before and matches the design system. The Inbox still stacks on mobile, and nothing reverted to unstyled.

**12e — Docs**
- [x] Rewrite `CODEBASE_EXPLANATION.md` to match the real files. It currently describes `[id]/layout.tsx`, `products/`, `integrations/` and `tailwind.config.ts`, none of which exist.
- [x] `README.md`: update to React 19 / Next.js 16, and repair the broken characters (`???` emojis, `\\\ash` code fences, words missing their first letter, like "ackend").
- [x] Repair the same broken characters in `CODEBASE_EXPLANATION.md` and `ifosiwewe.md`.
- [x] `SPEC.md`: replace its old copy of the roadmap with a link to this file, so there's only one roadmap.

**✅ Confirm 12e before moving on:** someone new could set up and run the project using only the README, and every file the docs mention actually exists.

**12f — Tick this roadmap**
- [x] Update the status table and checkboxes above to match what 12a–12e actually delivered.

**✅ Confirm Phase 12:** all of 12a–12f checked off, committed and pushed. Then start Phase 13.

---

## Phase 13 — Production-Ready *[new, Nov 2026]*

**Goal:** Turn the working prototype into something that can safely run for real businesses: deployed, resilient to slow or duplicate messages, correct with money, tested on every change, and observable when something breaks. Do it after Phase 12, one sub-step per task, in this order. When it's done, put Forr in front of 3–5 real vendors before building anything else.

**Ground rule from here:** write every significant decision down as a short ADR (Architecture Decision Record) in `docs/adr/`: one page per decision covering the context, what you chose, and why. 10b's payment model ended up decided by the code alone; ADRs stop that happening again.

**13a — Deploy** *(replaces 0.4)*
*Decided 30 Nov 2026: free to start - frontend on **Vercel** (Hobby), backend on **Render** (free web service, kept awake by an uptime ping), database on **Neon** (free Postgres). The local Docker Postgres stays the development database; production starts empty and `alembic upgrade head` runs on each deploy. Move to paid tiers when Forr charges customers.*
- [x] Pick Railway or Render and create three services: managed Postgres, the backend and the frontend. Put every env var from `.env.example` in the host's settings, never in git.
  **Status:** live since 2 Dec 2026: Neon (Frankfurt), Render `forr-backend` (Frankfurt), Vercel `forr-phi.vercel.app`; steps in `docs/deploy.md`. Email goes through Brevo's API because Render's free plan blocks SMTP.
- [x] Run `alembic upgrade head` automatically on each deploy.
  **Status:** part of the Render start command.
- [x] Set `PUBLIC_BASE_URL` to the real backend URL, and read CORS origins from an env var instead of hardcoding `localhost:3000`.
  **Status:** CORS reads `CORS_ORIGINS` (defaults to `FRONTEND_URL`); `PUBLIC_BASE_URL` gets set on Render.
- [x] Switch Telegram from polling to a webhook (`setWebhook` with a `secret_token`, checked on every request) and remove the poller from the API process.
  **Status:** connecting a bot sets its webhook with a per-business secret; the poller now only runs when `PUBLIC_BASE_URL` is empty (local development). Owners paste only the BotFather token; the Channels page links to BotFather and shows the bot's t.me link.
- [x] Point the Twilio sandbox at the deployed URL instead of ngrok.
  **Status:** replies are sent from the number the customer wrote to (the signed webhook's `To`), after a mistyped number made Twilio refuse them with error 63007.

**13a confirmed (2 Dec 2026):** on the live site with the laptop off: signup with email verification, then an AI reply on Telegram and on WhatsApp.

**✅ Confirm 13a before moving on:** sign up on the live site, create a business, and get an AI reply on both Telegram and WhatsApp with your laptop switched off.

**13b — Message queue, worker and duplicate protection**
*Decided 30 Nov 2026: the queue is a Postgres table and the worker runs inside the backend process, so it stays free (see `docs/adr/0001-postgres-job-queue.md`).*
- [x] Webhooks only save the incoming event and return `200` immediately. They no longer wait for the AI. (Twilio gives up after ~15s and retries, which can cause duplicate replies.)
- [x] Add an `inbound_events` table with a unique key on (channel, external ID): Twilio's `MessageSid`, Telegram's `update_id`. If the same event arrives twice, it's saved once and processed once.
- [x] Add a worker process that takes events from a queue (Redis + `arq`, or a Postgres table using `FOR UPDATE SKIP LOCKED`; record the choice in an ADR), runs the agent, and sends the reply through the channel's API, not as a TwiML response. Failed jobs retry with backoff.
- [x] Add one adapter per channel with the same interface: `parse_incoming()` → a standard message, and `send(reply)`. The Inbox and the agent never import Telegram- or Twilio-specific code, so adding Instagram later means writing one new adapter.
  **Status:** `inbound_events` (unique on business, channel, external ID), `services/queue.py` (SKIP LOCKED claim, 3 attempts with backoff, stuck jobs reclaimed after 5 min), `app/worker.py` (in-process by default), `services/channels.py` (parse + `send_text` per channel). Tests in `tests/integration/test_queue.py`. The confirm step below still needs doing by hand.

**✅ Confirm 13b before moving on:** send the same Twilio webhook twice and get exactly one reply. Stop the worker mid-message, restart it, and confirm the message is answered exactly once. Make Groq artificially slow (20s) and confirm the reply still arrives with no duplicates.

**13i — WhatsApp without keys (Meta Embedded Signup)** *[new, 30 Nov 2026]*
- [ ] Forr (you): create a Meta Business account, complete business verification, create a Meta app with the WhatsApp product, and apply to be a Tech Provider. Meta's review can take days to weeks: start now.
- [ ] Replace Twilio with Meta's WhatsApp Cloud API as a channel adapter (13b's adapter interface): receive webhooks (signature checked with the app secret), send replies through the Graph API.
- [ ] Channels page: "Connect WhatsApp" opens Meta's Embedded Signup popup; the backend exchanges the returned code for the business's access token and phone number ID, stores them encrypted, and subscribes the app to the business's WhatsApp account. The owner never sees a key.
- [ ] Keep the Twilio adapter only until every existing business has reconnected, then remove it.

**13c — Money, usage and status data**
- [x] Store prices as whole kobo (`Integer`) instead of `Float`, with a migration that converts existing products. Show naira only in the UI.
  **Status:** `products.price_kobo`; the API takes and returns whole kobo (above 0); owners type naira and the dashboard shows naira, with kobo when there are any. Migration `e5f7a9b1c3d6` rounds to the nearest kobo.
- [x] Replace the `total_tokens_used` counter with a `usage_events` table (business, conversation, message, model, prompt tokens, completion tokens, time). Totals are summed from it. The current read-modify-write loses updates when two messages arrive at once.
  **Status:** `usage_events`, one row per AI call; each business's old total kept as one `backfill` row (migration `d4e6f8a0b2c4`). Admin totals sum the table.
- [x] Define conversation statuses as an enum, with the allowed moves between them in one module (e.g. `ai_handling → needs_human`, `resolved_pending_feedback → ai_handling`). Every status change goes through it.
  **Status:** `services/conversation_status.py` (`change_status()`), plus a database check constraint on the allowed values; the Inbox answers 409 to a move that isn't allowed.
- [x] Add one `get_owned_business()` dependency that every business-scoped route uses, so an ownership check can't be forgotten in a new route.
  **Status:** `get_owned_business()` and `get_owned_conversation()` in `api/deps.py`; `tests/test_route_ownership.py` fails if a new scoped route skips them.

**13c confirmed in tests (2 Dec 2026):** dev prices identical before and after the migration; `test_two_replies_at_the_same_moment_both_count`; the illegal `limit_reached → resolved_pending_feedback` move is refused (`tests/test_conversation_status.py`). Still to check on the live site after deploying: product prices look the same.

**✅ Confirm 13c before moving on:** existing prices display unchanged after the migration. Two messages sent at the same moment both show up in token usage. An illegal status change (e.g. `limit_reached → resolved_pending_feedback`) gets rejected in a test.

**13d — CI and core tests**
- [x] Add a GitHub Actions workflow that runs on every pull request: `ruff` + `pytest` (with a Postgres service) for the backend; `tsc --noEmit`, `eslint` and `next build` for the frontend.
  **Status:** `.github/workflows/ci.yml`: ruff + pytest against Postgres 16, and tsc, eslint, next build, on every pull request and push to main.
- [x] Core tests: webhook signature checks, status transitions, the agent's tool flow (with Groq mocked), billing state changes, and ownership checks (user A can't read user B's business).
  **Status:** agent tool flow with Groq stubbed (tests/integration/test_agent_tools.py) and an ownership sweep over 29 business routes (test_ownership.py), on top of the existing signature, status and billing tests. 125 tests in total.
- [~] Protect the `main` branch: changes go through a pull request with green checks, including changes the AI assistant writes.
  **Status:** waiting on the repo owner: turn it on in GitHub settings (Branches > Add rule for main > require a pull request and the CI checks).

**✅ Confirm 13d before moving on:** open a pull request that deliberately breaks a test and watch CI block it, then fix it and watch it pass.

**13e — Paystack Subscriptions** *(replaces the one-off 30-day charge)*
*Deferred 2 Dec 2026: plans (Free / Pro / Premium by monthly conversations) stay as they are for now; come back to how each plan is paid for later.*
- [ ] Create Paystack Plans for Pro and Premium, and subscribe businesses through them so Paystack handles renewal, failed cards and cancellation.
- [ ] Handle `subscription.create`, `charge.success`, `invoice.payment_failed` and `subscription.disable`. Record every event in a `billing_events` table keyed by its Paystack ID, so processing the same event twice does nothing.
- [ ] Support paid-to-paid changes (Premium → Pro) as well as dropping to Free. A subscription that isn't renewed drops back to Free at the end of its period.

**✅ Confirm 13e before moving on:** in Paystack test mode, subscribe, renew (using a short test-plan interval), fail a payment, and cancel. The database matches Paystack after each step, and replaying the same webhook changes nothing.

**13f — Lighter signup, safer login**
- [x] Signup asks only for name, email and password. Make NIN, date of birth, gender, nationality, state, address and phone optional, and collect them only when a business sets up payouts (bank details / subaccount), where identity actually matters.
  **Status:** done in the revamp (Data sheet item 8); NIN etc. are no longer collected at all.
- [x] The backend sets the login token as an `httpOnly`, `Secure`, `SameSite=Lax` cookie (with a short-lived access token and a refresh token) instead of storing it with `js-cookie`, where any script on the page can read it.
  **Status:** done in the revamp: httpOnly access + refresh cookies, Secure when DEBUG=false.

**✅ Confirm 13f before moving on:** a new user can sign up in under a minute. `document.cookie` in the browser console doesn't show the token. Payouts can't be set up until the identity details are filled in.

**13g — Agent test set**
- [ ] Add 30–50 scripted test conversations in `backend/evals/`, each with an expected outcome (answer / escalate / payment link for a specific amount). Cover: normal product questions, off-catalogue questions, haggling for a discount, prompt-injection attempts ("ignore your instructions…"), and messages mixing English with Pidgin or Yoruba.
- [ ] Send tool results back to the model (a proper tool loop) instead of returning straight after the first tool call.
- [ ] Add a script that runs the set against the real model and reports a pass rate. Run it before every change to the prompt or the model, and don't ship a change that lowers the score.

**✅ Confirm 13g before moving on:** the test set passes at a level you're happy with and is written down as the baseline. A deliberately worse prompt makes the score drop.

**13h — Monitoring and typed API**
- [x] Add Sentry to the backend and frontend, plus structured JSON logs that carry a request ID and conversation ID.
  **Status:** `app/core/observability.py` (JSON logs with request, business and conversation IDs; `X-Request-ID` header; Sentry with no message text, bodies or cookies); `@sentry/nextjs` via `instrumentation*.ts` and `error.tsx`/`global-error.tsx`. Turned on by `SENTRY_DSN` / `NEXT_PUBLIC_SENTRY_DSN`: setup in `docs/monitoring.md`.
- [x] Get an alert when agent errors spike or Groq calls start failing.
  **Status:** AI failures are reported tagged `component=groq`; the alert rules are made in Sentry (`docs/monitoring.md`).
- [ ] Generate frontend types from FastAPI's `/openapi.json` (`openapi-typescript`) and use them in 12d's shared API helper, so a backend change that breaks the frontend fails at build time.

**✅ Confirm Phase 13:** a deliberately thrown error shows up in Sentry within a minute. Renaming a backend field breaks the frontend build in CI. Then onboard 3–5 real vendors and collect their feedback weekly before picking up anything from the list below.

---

## After Phase 13 — still open from earlier phases

Pick these up one at a time, in roughly this order:

- [~] **10b — Make the marketplace decision deliberately.** *Partly decided 2 Dec 2026 (`docs/adr/0002-no-cut-of-sales.md`): keep subaccounts, Forr takes no cut, the business pays Paystack's fee. Still open: compliance of routing payments through Forr's account.* The subaccount/split-payment model is already built. Either keep it, and look at what holding other businesses' money means for compliance, or move to per-business keys.
- [ ] **9b — Conversion and sales analytics**, once 10b's payments are confirmed paid.
- [ ] **6a — Custom knowledge fields:** let owners add their own key–value facts, and pass all of them to the agent, not just the three fixed ones.
- [ ] **4c — Images / OCR** product upload.
- [ ] **5c — Instagram / Facebook** via Meta.
- [ ] **Scaling:** the Telegram poller checks each business one after another (up to ~2s each), so replies slow down as businesses are added. Moving to webhooks (13a) fixes this.

---

*Work top to bottom. If a phase turns out to need its own sub-map (Phase 6's agent wiring is the most likely candidate), just ask and we'll break that one down further.*
