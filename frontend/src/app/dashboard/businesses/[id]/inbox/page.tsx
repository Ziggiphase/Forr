"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Bot, CheckCheck, Hand, Inbox, MessageCircle, RotateCcw, Send, SendHorizontal, UserRound } from "lucide-react";
import MessageBody, { previewText } from "@/components/app/inbox/MessageBody";
import { Badge, buttonClass, EmptyState, ErrorState, NotFoundState, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { channelLabel, conversationStatus, timeAgo } from "@/lib/format";
import { businessPath } from "@/lib/site";
import { usePoll } from "@/lib/usePoll";

// Site Blueprint: Inbox card. List | thread | customer panel; one column at a time on phones.

type Conversation = {
  id: string;
  channel: string;
  customer_identifier: string;
  customer_name: string | null;
  status: string;
  is_unread: boolean;
  last_activity_at: string;
  created_at: string;
  last_message: string | null;
  last_sender: string | null;
};
type Message = { id: string; sender_type: "customer" | "ai" | "human" | string; content: string; created_at: string };
type Filter = "all" | "unread" | "needs" | "resolved";

const FILTERS: { key: Filter; label: string; test: (c: Conversation) => boolean }[] = [
  { key: "all", label: "All", test: () => true },
  { key: "unread", label: "Unread", test: (c) => c.is_unread },
  { key: "needs", label: "Needs you", test: (c) => c.status === "needs_human" || c.status === "limit_reached" },
  { key: "resolved", label: "Resolved", test: (c) => c.status === "resolved" || c.status === "resolved_pending_feedback" },
];

const customerName = (c: Conversation) => c.customer_name || c.customer_identifier.replace(/^whatsapp:/, "");

export default function InboxPage() {
  return (
    <Suspense>
      <InboxView />
    </Suspense>
  );
}

function InboxView() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const selectedId = useSearchParams().get("conversation");
  const [filter, setFilter] = useState<Filter>("all");

  const loadList = useCallback(() => api<Conversation[]>(`/businesses/${id}/conversations`), [id]);
  const [list, refreshList, mutateList] = usePoll(loadList, 5000);

  const select = (convId: string | null) => router.replace(convId ? `?conversation=${convId}` : "?", { scroll: false });
  const conversations = useMemo(() => list.data ?? [], [list.data]);
  const shown = conversations.filter(FILTERS.find((f) => f.key === filter)!.test);
  const selected = conversations.find((c) => c.id === selectedId) ?? null;

  if (list.loading) return <InboxSkeleton />;
  if (!list.data && list.error) return <div className="p-6">{list.notFound ? <NotFoundState what="business" /> : <ErrorState message={list.error} onRetry={refreshList} />}</div>;

  if (conversations.length === 0)
    return (
      <div className="p-4 sm:p-6">
        <EmptyState
          icon={<Inbox className="h-8 w-8" aria-hidden />}
          title="No conversations yet"
          text="When customers message your business on WhatsApp or Telegram, their chats appear here."
          action={
            <Link href={businessPath(id, "channels")} className={buttonClass.primary}>
              Connect a channel
            </Link>
          }
        />
      </div>
    );

  return (
    <div className="flex min-h-0 flex-1">
      {/* Conversation list */}
      <section className={`${selectedId ? "hidden lg:flex" : "flex"} w-full flex-col border-r border-line lg:w-80 lg:shrink-0`} aria-label="Conversations">
        <div className="flex flex-wrap gap-1 border-b border-line p-2" role="tablist" aria-label="Filter conversations">
          {FILTERS.map((f) => {
            const count = conversations.filter(f.test).length;
            return (
              <button
                key={f.key}
                type="button"
                role="tab"
                aria-selected={filter === f.key}
                onClick={() => setFilter(f.key)}
                className={`rounded-lg px-2.5 py-1 text-sm font-medium ${filter === f.key ? "bg-ink text-white" : "text-ink hover:bg-mist"}`}
              >
                {f.label}
                {f.key !== "all" && count > 0 && <span className="ml-1 opacity-70">{count}</span>}
              </button>
            );
          })}
        </div>
        {list.error && <p className="border-b border-line bg-coral-tint px-3 py-2 text-xs text-ink" role="status">Couldn&apos;t refresh. Retrying…</p>}
        <ul className="min-h-0 flex-1 divide-y divide-line overflow-y-auto">
          {shown.length === 0 && <li className="px-4 py-10 text-center text-sm text-slate">Nothing here.</li>}
          {shown.map((c) => (
            <li key={c.id}>
              <button
                type="button"
                onClick={() => select(c.id)}
                aria-current={c.id === selectedId ? "true" : undefined}
                className={`flex w-full gap-3 px-4 py-3 text-left hover:bg-warm ${c.id === selectedId ? "bg-warm" : ""}`}
              >
                <span className={`mt-1.5 h-2 w-2 shrink-0 rounded-full ${c.is_unread ? "bg-coral" : "bg-transparent"}`} aria-label={c.is_unread ? "Unread" : undefined} />
                <span className="min-w-0 flex-1">
                  <span className="flex items-baseline justify-between gap-2">
                    <span className={`truncate text-sm ${c.is_unread ? "font-semibold text-ink" : "font-medium text-ink"}`}>{customerName(c)}</span>
                    <span className="shrink-0 text-xs text-slate">{timeAgo(c.last_activity_at)}</span>
                  </span>
                  <span className="mt-0.5 block truncate text-xs text-slate">
                    {c.last_sender === "ai" ? "Agent: " : c.last_sender === "human" ? "You: " : ""}
                    {c.last_message ? previewText(c.last_message) : "No messages"}
                  </span>
                  <span className="mt-1 flex items-center gap-2 text-xs text-slate">
                    {c.channel === "whatsapp" ? <MessageCircle className="h-3.5 w-3.5" aria-hidden /> : <Send className="h-3.5 w-3.5" aria-hidden />}
                    {channelLabel(c.channel)}
                    {(c.status === "needs_human" || c.status === "limit_reached") && <Badge tone="attention">{conversationStatus[c.status].label}</Badge>}
                  </span>
                </span>
              </button>
            </li>
          ))}
        </ul>
      </section>

      {/* Thread + customer panel */}
      {selectedId ? (
        selected ? (
          <Thread
            key={selected.id}
            businessId={id}
            conversation={selected}
            onBack={() => select(null)}
            onChanged={(patch) => {
              mutateList((all) => all.map((c) => (c.id === selected.id ? { ...c, ...patch } : c)));
              refreshList();
            }}
          />
        ) : (
          <div className="flex-1 p-6">
            <NotFoundState what="conversation" />
          </div>
        )
      ) : (
        <div className="hidden flex-1 items-center justify-center text-sm text-slate lg:flex">Choose a conversation to read it.</div>
      )}
    </div>
  );
}

function Thread({
  businessId,
  conversation: c,
  onBack,
  onChanged,
}: {
  businessId: string;
  conversation: Conversation;
  onBack: () => void;
  onChanged: (patch: Partial<Conversation>) => void;
}) {
  const loadMessages = useCallback(() => api<Message[]>(`/conversations/${c.id}/messages`), [c.id]);
  const [messages, refreshMessages] = usePoll(loadMessages, 4000);
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [statusBusy, setStatusBusy] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);
  const count = messages.data?.length ?? 0;

  // Opening a conversation marks it read.
  useEffect(() => {
    if (c.is_unread)
      api(`/conversations/${c.id}/read`, { method: "PUT" }).then(() => {
        onChanged({ is_unread: false });
        // Lets the sidebar's Inbox badge update (AppFrame listens for this).
        window.dispatchEvent(new Event("forr:inbox-changed"));
      }, () => undefined);
    // Only when the conversation (or its unread flag) changes.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [c.id, c.is_unread]);

  // Keep the newest message in view.
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [count]);

  async function setStatus(status: string) {
    setStatusBusy(true);
    setError("");
    try {
      await api(`/conversations/${c.id}/status`, { method: "PUT", json: { status } });
      onChanged({ status });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setStatusBusy(false);
    }
  }

  async function send(e?: React.FormEvent) {
    e?.preventDefault();
    const text = draft.trim();
    if (!text) return;
    setSending(true);
    setError("");
    try {
      // Replying takes over from the AI, so it doesn't answer at the same time.
      if (c.status === "ai_handling") {
        await api(`/conversations/${c.id}/status`, { method: "PUT", json: { status: "manual" } });
        onChanged({ status: "manual" });
      }
      await api(`/conversations/${c.id}/messages`, { method: "POST", json: { content: text } });
      setDraft("");
      refreshMessages();
      onChanged({ last_message: text, last_sender: "human" });
    } catch (err) {
      setError(`Not sent: ${errorText(err)}`);
    } finally {
      setSending(false);
    }
  }

  const status = conversationStatus[c.status] ?? { label: c.status, tone: "muted" as const };
  const aiActive = c.status === "ai_handling";
  const resolved = c.status === "resolved" || c.status === "resolved_pending_feedback";

  return (
    <>
      <section className="flex min-w-0 flex-1 flex-col" aria-label={`Conversation with ${customerName(c)}`}>
        <header className="flex flex-wrap items-center gap-3 border-b border-line px-4 py-3">
          <button type="button" onClick={onBack} className="rounded-lg p-1 text-slate hover:bg-mist lg:hidden" aria-label="Back to conversations">
            <ArrowLeft className="h-5 w-5" />
          </button>
          <div className="min-w-0 flex-1">
            <p className="truncate font-semibold text-ink">{customerName(c)}</p>
            <p className="flex items-center gap-2 text-xs text-slate">
              {channelLabel(c.channel)} <Badge tone={status.tone}>{status.label}</Badge>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {aiActive ? (
              <button type="button" disabled={statusBusy} onClick={() => setStatus("manual")} className={buttonClass.secondary}>
                <Hand className="h-4 w-4" aria-hidden /> Take over from AI
              </button>
            ) : (
              <button type="button" disabled={statusBusy} onClick={() => setStatus("ai_handling")} className={buttonClass.secondary}>
                <Bot className="h-4 w-4" aria-hidden /> Hand back to AI
              </button>
            )}
            {!resolved && (
              <button type="button" disabled={statusBusy} onClick={() => setStatus("resolved")} className={buttonClass.secondary}>
                <CheckCheck className="h-4 w-4" aria-hidden /> Mark resolved
              </button>
            )}
          </div>
        </header>

        {c.status === "limit_reached" && (
          <p className="border-b border-line bg-coral-tint px-4 py-2 text-sm text-ink">
            The agent is paused for this customer because the plan limit is reached.{" "}
            <Link href={businessPath(businessId, "billing")} className="font-medium text-coral-hover underline">
              Upgrade plan
            </Link>
          </p>
        )}

        <div className="min-h-0 flex-1 overflow-y-auto bg-mist/50 px-4 py-4">
          {messages.loading ? (
            <div className="space-y-3">
              <Skeleton className="h-12 w-2/3" />
              <Skeleton className="ml-auto h-12 w-1/2" />
            </div>
          ) : messages.error && !messages.data ? (
            <ErrorState message={messages.error} onRetry={refreshMessages} />
          ) : (
            <ol className="space-y-3">
              {(messages.data ?? []).map((m) => (
                <li key={m.id} className={`flex ${m.sender_type === "customer" ? "justify-start" : "justify-end"}`}>
                  <div
                    className={`max-w-[80%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
                      m.sender_type === "customer" ? "rounded-bl-sm bg-white text-ink" : m.sender_type === "ai" ? "rounded-br-sm bg-ink text-white" : "rounded-br-sm bg-coral text-white"
                    }`}
                  >
                    <p className="mb-0.5 flex items-center gap-1 text-[11px] font-semibold opacity-75">
                      {m.sender_type === "customer" ? <UserRound className="h-3 w-3" aria-hidden /> : m.sender_type === "ai" ? <Bot className="h-3 w-3" aria-hidden /> : null}
                      {m.sender_type === "customer" ? customerName(c) : m.sender_type === "ai" ? "AI agent" : "You"} ·{" "}
                      {new Date(m.created_at).toLocaleTimeString("en-NG", { hour: "2-digit", minute: "2-digit" })}
                    </p>
                    <MessageBody businessId={businessId} content={m.content} />
                  </div>
                </li>
              ))}
            </ol>
          )}
          <div ref={bottom} />
        </div>

        <form onSubmit={send} className="border-t border-line p-3">
          {error && (
            <p className="mb-2 rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
              {error}
            </p>
          )}
          <div className="flex items-end gap-2">
            <textarea
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  send();
                }
              }}
              rows={2}
              placeholder={aiActive ? "Write a reply (this takes over from the AI)…" : "Write a reply…"}
              aria-label="Reply"
              className="min-h-[2.75rem] flex-1 resize-none rounded-lg border-line text-sm focus:border-coral focus:ring-coral"
            />
            <button type="submit" disabled={sending || !draft.trim()} className={buttonClass.primary} aria-label="Send reply">
              <SendHorizontal className="h-4 w-4" aria-hidden />
              <span className="hidden sm:inline">{sending ? "Sending…" : "Send"}</span>
            </button>
          </div>
          <p className="mt-1 text-xs text-slate">Enter to send, Shift + Enter for a new line.</p>
        </form>
      </section>

      <aside className="hidden w-72 shrink-0 border-l border-line p-5 xl:block" aria-label="Customer details">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate">Customer</p>
        <p className="mt-2 font-semibold text-ink">{customerName(c)}</p>
        <dl className="mt-4 space-y-3 text-sm">
          <div>
            <dt className="text-xs text-slate">Channel</dt>
            <dd className="text-ink">{channelLabel(c.channel)}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate">{c.channel === "whatsapp" ? "Phone" : "Telegram chat ID"}</dt>
            <dd className="break-all text-ink">{c.customer_identifier.replace(/^whatsapp:/, "")}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate">First message</dt>
            <dd className="text-ink">{new Date(c.created_at).toLocaleDateString("en-NG", { day: "numeric", month: "short", year: "numeric" })}</dd>
          </div>
          <div>
            <dt className="text-xs text-slate">Who&apos;s replying</dt>
            <dd className="text-ink">{aiActive ? "AI agent" : resolved ? "Nobody (resolved)" : "You"}</dd>
          </div>
        </dl>
        {resolved && (
          <button type="button" onClick={() => setStatus("ai_handling")} disabled={statusBusy} className={`${buttonClass.secondary} mt-6 w-full`}>
            <RotateCcw className="h-4 w-4" aria-hidden /> Reopen
          </button>
        )}
      </aside>
    </>
  );
}

function InboxSkeleton() {
  return (
    <div className="flex min-h-0 flex-1" role="status" aria-label="Loading">
      <div className="w-full space-y-3 border-r border-line p-4 lg:w-80">
        {Array.from({ length: 6 }, (_, i) => (
          <Skeleton key={i} className="h-14" />
        ))}
      </div>
      <div className="hidden flex-1 p-6 lg:block">
        <Skeleton className="h-full" />
      </div>
    </div>
  );
}
