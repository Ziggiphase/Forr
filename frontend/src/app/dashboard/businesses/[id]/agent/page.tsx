"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import TestChat from "@/components/app/agent/TestChat";
import { buttonClass, Card, ErrorState, NotFoundState, PageHeader, Skeleton, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import type { Business } from "@/lib/types";
import { useLoad } from "@/lib/useLoad";

type Faq = { question: string; answer: string };
type Config = { delivery_fee: string; return_policy: string; business_hours: string; faqs: Faq[]; tone: string };
type AgentBusiness = Business & { agent_knowledge: Record<string, unknown>; agent_tone: string | null; updated_at: string };

const PRESETS = [
  { label: "Friendly", tone: "Friendly and warm, short replies, the odd emoji." },
  { label: "Professional", tone: "Professional and polite, clear and to the point, no emojis." },
];

function toConfig(b: AgentBusiness): Config {
  const kb = b.agent_knowledge ?? {};
  const text = (k: string) => (typeof kb[k] === "string" ? (kb[k] as string) : "");
  const faqs = Array.isArray(kb.faqs) ? (kb.faqs as Faq[]).map((f) => ({ question: String(f.question ?? ""), answer: String(f.answer ?? "") })) : [];
  return { delivery_fee: text("delivery_fee"), return_policy: text("return_policy"), business_hours: text("business_hours"), faqs, tone: b.agent_tone ?? "" };
}

export default function AgentPage() {
  const { id } = useParams<{ id: string }>();
  const [state, reload] = useLoad(useCallback(() => api<AgentBusiness>(`/businesses/${id}`), [id]));

  if (state.status === "loading") return <Skeleton className="mx-auto h-96 w-full max-w-4xl" />;
  if (state.status === "error") return state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />;
  return <AgentEditor key={state.data.updated_at} business={state.data} />;
}

function AgentEditor({ business }: { business: AgentBusiness }) {
  const [enabled, setEnabled] = useState(business.agent_enabled);
  const [switching, setSwitching] = useState(false);
  const [switchError, setSwitchError] = useState("");
  const [saved, setSaved] = useState<Config>(() => toConfig(business));
  const [config, setConfig] = useState<Config>(saved);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  const dirty = useMemo(() => JSON.stringify(config) !== JSON.stringify(saved), [config, saved]);
  const preset = PRESETS.find((p) => p.tone === config.tone);
  const [customTone, setCustomTone] = useState(!preset && !!config.tone);

  // Warn before leaving with unsaved changes (Site Blueprint: AI Agent card).
  useEffect(() => {
    if (!dirty) return;
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  async function toggle() {
    setSwitching(true);
    setSwitchError("");
    try {
      await api(`/businesses/${business.id}/agent-mode`, { method: "PUT", json: { agent_enabled: !enabled } });
      setEnabled(!enabled);
    } catch (err) {
      setSwitchError(errorText(err));
    } finally {
      setSwitching(false);
    }
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    const faqs = config.faqs.map((f) => ({ question: f.question.trim(), answer: f.answer.trim() }));
    if (faqs.some((f) => !f.question !== !f.answer)) return setMessage({ ok: false, text: "Each question needs an answer (or remove it)." });
    setBusy(true);
    try {
      const knowledge = {
        delivery_fee: config.delivery_fee.trim(),
        return_policy: config.return_policy.trim(),
        business_hours: config.business_hours.trim(),
        faqs: faqs.filter((f) => f.question && f.answer),
      };
      await api(`/businesses/${business.id}/agent-config`, { method: "PUT", json: { agent_knowledge: knowledge, agent_tone: config.tone.trim() || null } });
      const next = { ...config, ...knowledge, tone: config.tone.trim() };
      setSaved(next);
      setConfig(next);
      setMessage({ ok: true, text: "Saved. The agent uses these from its next reply." });
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  const setField = (key: "delivery_fee" | "return_policy" | "business_hours") => (e: React.ChangeEvent<HTMLInputElement>) =>
    setConfig({ ...config, [key]: e.target.value });
  const setFaq = (i: number, key: keyof Faq, value: string) => setConfig({ ...config, faqs: config.faqs.map((f, j) => (j === i ? { ...f, [key]: value } : f)) });

  return (
    <div className="mx-auto w-full max-w-4xl space-y-6">
      <PageHeader title="AI Agent" subtitle="What your agent knows and how it sounds. It only answers from this page and your Products." />

      <Card className="flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <p className="font-semibold text-ink">Agent is {enabled ? "on" : "off"}</p>
          <p className="text-sm text-slate">{enabled ? "It answers new messages straight away." : "New messages wait for you in the Inbox."}</p>
          {switchError && <p className="mt-1 text-sm text-error" role="alert">{switchError}</p>}
        </div>
        <button
          type="button"
          role="switch"
          aria-checked={enabled}
          aria-label="AI agent on or off"
          disabled={switching}
          onClick={toggle}
          className={`relative h-7 w-12 rounded-full transition-colors disabled:opacity-60 ${enabled ? "bg-coral" : "bg-line"}`}
        >
          <span className={`absolute top-1 h-5 w-5 rounded-full bg-white shadow transition-all ${enabled ? "left-6" : "left-1"}`} />
        </button>
      </Card>

      <form onSubmit={save} className="space-y-6">
        <Card className="space-y-4 p-5">
          <h2 className="font-semibold text-ink">Business facts</h2>
          <p className="-mt-2 text-sm text-slate">Leave one blank and the agent hands those questions to you.</p>
          {business.delivery_pricing ? (
            <label className="block text-sm font-medium text-ink">
              Delivery notes <span className="font-normal text-slate">(optional)</span>
              <input value={config.delivery_fee} onChange={setField("delivery_fee")} className={inputClass} placeholder="e.g. Same-day delivery for orders before 2pm" />
              <span className="mt-1 block text-xs font-normal text-slate">
                Your agent quotes the fees from{" "}
                <Link href={`/dashboard/businesses/${business.id}/settings`} className="font-medium text-coral hover:underline">
                  Delivery fees in Settings
                </Link>
                .
              </span>
            </label>
          ) : (
            <label className="block text-sm font-medium text-ink">
              Delivery fees
              <input value={config.delivery_fee} onChange={setField("delivery_fee")} className={inputClass} placeholder="e.g. ₦1,500 within Lagos, ₦3,000 elsewhere" />
              <span className="mt-1 block text-xs font-normal text-slate">
                To add the fee to what customers pay at checkout, set{" "}
                <Link href={`/dashboard/businesses/${business.id}/settings`} className="font-medium text-coral hover:underline">
                  Delivery fees in Settings
                </Link>
                .
              </span>
            </label>
          )}
          <label className="block text-sm font-medium text-ink">
            Returns
            <input value={config.return_policy} onChange={setField("return_policy")} className={inputClass} placeholder="e.g. Unused items can be exchanged within 7 days" />
          </label>
          <label className="block text-sm font-medium text-ink">
            Opening hours
            <input value={config.business_hours} onChange={setField("business_hours")} className={inputClass} placeholder="e.g. Monday to Saturday, 9am to 6pm" />
          </label>
        </Card>

        <Card className="space-y-4 p-5">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="font-semibold text-ink">Your own answers</h2>
              <p className="text-sm text-slate">Questions customers ask often, answered the way you want.</p>
            </div>
            <button type="button" onClick={() => setConfig({ ...config, faqs: [...config.faqs, { question: "", answer: "" }] })} className={buttonClass.secondary}>
              <Plus className="h-4 w-4" aria-hidden /> Add question
            </button>
          </div>
          {config.faqs.length === 0 && <p className="text-sm text-slate">None yet. Example: &ldquo;Do you gift wrap?&rdquo; &rarr; &ldquo;Yes, for free.&rdquo;</p>}
          {config.faqs.map((f, i) => (
            <div key={i} className="grid gap-3 rounded-xl border border-line p-4 sm:grid-cols-[1fr_1fr_auto]">
              <label className="block text-xs font-medium text-slate">
                Question
                <input value={f.question} onChange={(e) => setFaq(i, "question", e.target.value)} className={inputClass} />
              </label>
              <label className="block text-xs font-medium text-slate">
                Answer
                <input value={f.answer} onChange={(e) => setFaq(i, "answer", e.target.value)} className={inputClass} />
              </label>
              <button
                type="button"
                onClick={() => setConfig({ ...config, faqs: config.faqs.filter((_, j) => j !== i) })}
                className="self-end rounded-lg p-2 text-slate hover:bg-mist hover:text-error"
                aria-label={`Remove question ${i + 1}`}
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </Card>

        <Card className="space-y-4 p-5">
          <h2 className="font-semibold text-ink">Tone</h2>
          <div className="flex flex-wrap gap-2">
            {PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                aria-pressed={!customTone && config.tone === p.tone}
                onClick={() => {
                  setCustomTone(false);
                  setConfig({ ...config, tone: p.tone });
                }}
                className={`rounded-lg border px-4 py-2 text-sm font-medium ${!customTone && config.tone === p.tone ? "border-ink bg-ink text-white" : "border-line text-ink hover:border-ink"}`}
              >
                {p.label}
              </button>
            ))}
            <button
              type="button"
              aria-pressed={customTone}
              onClick={() => setCustomTone(true)}
              className={`rounded-lg border px-4 py-2 text-sm font-medium ${customTone ? "border-ink bg-ink text-white" : "border-line text-ink hover:border-ink"}`}
            >
              My own words
            </button>
          </div>
          {customTone && (
            <textarea
              value={config.tone}
              onChange={(e) => setConfig({ ...config, tone: e.target.value })}
              rows={3}
              aria-label="Describe the agent's tone"
              placeholder="e.g. Chatty and fun, call customers 'Chief', keep replies under three lines."
              className={inputClass}
            />
          )}
        </Card>

        <div className="sticky bottom-0 -mx-4 flex flex-wrap items-center justify-end gap-3 border-t border-line bg-white/95 px-4 py-3 sm:-mx-6 sm:px-6">
          {message && (!dirty || !message.ok) && (
            <p className={`mr-auto text-sm ${message.ok ? "text-ink" : "text-error"}`} role={message.ok ? "status" : "alert"}>
              {message.text}
            </p>
          )}
          {dirty && (!message || message.ok) && <p className="mr-auto text-sm text-coral-hover">You have unsaved changes.</p>}
          <button type="button" disabled={!dirty || busy} onClick={() => setConfig(saved)} className={buttonClass.secondary}>
            Undo changes
          </button>
          <button type="submit" disabled={!dirty || busy} className={buttonClass.primary}>
            {busy ? "Saving…" : "Save"}
          </button>
        </div>
      </form>

      <TestChat businessId={business.id} unsaved={dirty} />
    </div>
  );
}
