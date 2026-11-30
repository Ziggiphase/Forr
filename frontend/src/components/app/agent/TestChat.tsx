"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, RotateCcw, SendHorizontal, ThumbsDown, ThumbsUp } from "lucide-react";
import { buttonClass, Card } from "@/components/app/ui";
import { api } from "@/lib/api";

// Site Blueprint, AI sheet #3: Test your agent. Same instructions, products and facts as the real
// agent; the reply streams in; nothing real happens (no orders, no hand-offs, no plan usage).

type Turn = { role: "user" | "assistant"; content: string; rating?: "up" | "down"; done?: boolean };

export default function TestChat({ businessId, unsaved }: { businessId: string; unsaved: boolean }) {
  const [turns, setTurns] = useState<Turn[]>([]);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "nearest" });
  }, [turns]);

  async function send(e?: React.FormEvent) {
    e?.preventDefault();
    const message = draft.trim();
    if (!message || busy) return;
    const history = turns.map(({ role, content }) => ({ role, content }));
    setDraft("");
    setError("");
    setBusy(true);
    setTurns([...turns, { role: "user", content: message }, { role: "assistant", content: "" }]);

    const post = () =>
      fetch(`/api/v1/businesses/${businessId}/agent/test`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message, history }),
      });
    try {
      let res = await post();
      if (res.status === 401 && (await fetch("/api/v1/auth/refresh", { method: "POST" })).ok) res = await post();
      if (!res.ok || !res.body) {
        const data = await res.json().catch(() => null);
        throw new Error(typeof data?.detail === "string" ? data.detail : "The agent is unavailable right now.");
      }
      // Show the reply as it streams in.
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let text = "";
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        text += decoder.decode(value, { stream: true });
        setTurns((all) => [...all.slice(0, -1), { role: "assistant", content: text }]);
      }
      setTurns((all) => [...all.slice(0, -1), { role: "assistant", content: text || "(No reply.)", done: true }]);
    } catch (err) {
      setTurns((all) => all.slice(0, -2));
      setDraft(message);
      setError(err instanceof Error ? err.message : "The agent is unavailable right now.");
    } finally {
      setBusy(false);
    }
  }

  function rate(index: number, rating: "up" | "down") {
    const reply = turns[index];
    const question = turns[index - 1]?.content ?? "";
    setTurns(turns.map((t, i) => (i === index ? { ...t, rating } : t)));
    api(`/businesses/${businessId}/agent/test/rating`, { method: "POST", json: { rating, message: question, reply: reply.content } }).catch(() => undefined);
  }

  return (
    <Card className="flex flex-col">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
        <div>
          <h2 className="font-semibold text-ink">Test your agent</h2>
          <p className="text-sm text-slate">Ask what a customer would. Nothing here reaches customers, creates orders or uses your plan.</p>
        </div>
        {turns.length > 0 && (
          <button type="button" onClick={() => setTurns([])} disabled={busy} className={buttonClass.secondary}>
            <RotateCcw className="h-4 w-4" aria-hidden /> New chat
          </button>
        )}
      </div>
      {unsaved && <p className="border-b border-line bg-coral-tint px-5 py-2 text-sm text-ink">You have unsaved changes. The test uses your saved settings, so save first to try them.</p>}

      <div className="max-h-[28rem] min-h-[12rem] space-y-3 overflow-y-auto bg-mist/50 px-5 py-4" aria-live="polite">
        {turns.length === 0 && (
          <p className="py-8 text-center text-sm text-slate">Try &ldquo;How much is delivery?&rdquo; or &ldquo;I want to buy two of your best seller&rdquo;.</p>
        )}
        {turns.map((t, i) =>
          t.role === "user" ? (
            <p key={i} className="ml-auto max-w-[80%] whitespace-pre-wrap rounded-2xl rounded-br-sm bg-coral px-3 py-2 text-sm text-white">
              {t.content}
            </p>
          ) : (
            <div key={i} className="max-w-[85%]">
              <div className="whitespace-pre-wrap rounded-2xl rounded-bl-sm bg-white px-3 py-2 text-sm text-ink">
                <span className="mb-0.5 flex items-center gap-1 text-[11px] font-semibold text-slate">
                  <Bot className="h-3 w-3" aria-hidden /> Your agent
                </span>
                {t.content || <span className="text-slate">Thinking…</span>}
              </div>
              {t.done && (
                <div className="mt-1 flex gap-1" aria-label="Rate this reply">
                  {(["up", "down"] as const).map((r) => (
                    <button
                      key={r}
                      type="button"
                      onClick={() => rate(i, r)}
                      aria-pressed={t.rating === r}
                      aria-label={r === "up" ? "Good reply" : "Bad reply"}
                      className={`rounded-md p-1 ${t.rating === r ? "bg-ink text-white" : "text-slate hover:bg-white hover:text-ink"}`}
                    >
                      {r === "up" ? <ThumbsUp className="h-3.5 w-3.5" /> : <ThumbsDown className="h-3.5 w-3.5" />}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ),
        )}
        <div ref={bottom} />
      </div>

      <form onSubmit={send} className="border-t border-line p-3">
        {error && (
          <p className="mb-2 rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
            {error}
          </p>
        )}
        <div className="flex gap-2">
          <input
            value={draft}
            onChange={(e) => setDraft(e.target.value)}
            maxLength={2000}
            placeholder="Message your agent as a customer…"
            aria-label="Test message"
            className="flex-1 rounded-lg border-line text-sm focus:border-coral focus:ring-coral"
          />
          <button type="submit" disabled={busy || !draft.trim()} className={buttonClass.primary} aria-label="Send test message">
            <SendHorizontal className="h-4 w-4" aria-hidden />
          </button>
        </div>
      </form>
    </Card>
  );
}
