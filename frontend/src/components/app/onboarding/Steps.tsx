"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { CheckCircle2, MessageCircle, Send } from "lucide-react";
import { TelegramForm, WhatsAppForm } from "@/components/app/channels/ConnectForms";
import { buttonClass, Card, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { nairaToKobo } from "@/lib/catalogue";
import { naira } from "@/lib/format";
import { businessPath, plans } from "@/lib/site";
import type { Business } from "@/lib/types";

// Product categories offered when adding a product (same list as the Products page).
const CATEGORIES = ["Electronics", "Clothing & Apparel", "Food & Groceries", "Health & Beauty", "Home & Furniture", "Services", "Other"];

function StepCard({ title, text, children, footer }: { title: string; text: string; children: React.ReactNode; footer: React.ReactNode }) {
  return (
    <Card className="p-6 sm:p-8">
      <h1 className="font-serif text-4xl text-ink">{title}</h1>
      <p className="mt-2 text-slate">{text}</p>
      <div className="mt-8">{children}</div>
      <div className="mt-8 flex flex-wrap items-center justify-end gap-3 border-t border-line pt-6">{footer}</div>
    </Card>
  );
}

function Message({ error, children }: { error?: boolean; children: React.ReactNode }) {
  return (
    <p className={`mt-3 rounded-lg px-3 py-2 text-sm ${error ? "bg-error-container text-error" : "bg-sky-tint text-ink"}`} role={error ? "alert" : "status"}>
      {children}
    </p>
  );
}

// ---- Step 2: connect a channel -------------------------------------------

export function ChannelStep({ business, onNext }: { business: Business; onNext: () => void }) {
  const [telegram, setTelegram] = useState(business.is_telegram_connected);
  const [whatsapp, setWhatsapp] = useState(business.is_whatsapp_connected);
  const connected = telegram || whatsapp;

  return (
    <StepCard
      title="Connect a channel"
      text="Choose where customers will message your agent. You can add the other one later in Channels."
      footer={
        <>
          {!connected && (
            <button type="button" onClick={onNext} className={buttonClass.secondary}>
              Skip for now
            </button>
          )}
          <button type="button" onClick={onNext} disabled={!connected} className={buttonClass.primary}>
            Continue
          </button>
        </>
      }
    >
      <div className="space-y-4">
        <TelegramConnect businessId={business.id} connected={telegram} onConnected={() => setTelegram(true)} />
        <WhatsAppConnect businessId={business.id} connected={whatsapp} onConnected={() => setWhatsapp(true)} />
      </div>
    </StepCard>
  );
}

function Connected({ name }: { name: string }) {
  return (
    <p className="flex items-center gap-2 text-sm font-medium text-ink">
      <CheckCircle2 className="h-5 w-5 text-coral" aria-hidden /> {name} connected
    </p>
  );
}

function ChannelBox({ icon, name, connected, children }: { icon: React.ReactNode; name: string; connected: boolean; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-line p-5">
      <h2 className="flex items-center gap-2 font-semibold text-ink">
        {icon} {name}
      </h2>
      <div className="mt-3">{connected ? <Connected name={name} /> : children}</div>
    </div>
  );
}

function TelegramConnect({ businessId, connected, onConnected }: { businessId: string; connected: boolean; onConnected: () => void }) {
  return (
    <ChannelBox icon={<Send className="h-5 w-5 text-coral" aria-hidden />} name="Telegram" connected={connected}>
      <TelegramForm businessId={businessId} onConnected={onConnected} />
    </ChannelBox>
  );
}

function WhatsAppConnect({ businessId, connected, onConnected }: { businessId: string; connected: boolean; onConnected: () => void }) {
  return (
    <ChannelBox icon={<MessageCircle className="h-5 w-5 text-coral" aria-hidden />} name="WhatsApp" connected={connected}>
      <WhatsAppForm businessId={businessId} onConnected={onConnected} />
    </ChannelBox>
  );
}

// ---- Step 3: add products --------------------------------------------------

type Added = { id: string; name: string; price_kobo: number };

export function ProductStep({ business, onNext }: { business: Business; onNext: () => void }) {
  const [added, setAdded] = useState<Added[]>([]);
  const [form, setForm] = useState({ name: "", price: "", quantity: "1", category: CATEGORIES[0] });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function add(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    const price = Number(form.price);
    const quantity = Number(form.quantity);
    if (!form.name.trim()) return setError("Give the product a name.");
    if (!Number.isFinite(price) || nairaToKobo(price) <= 0) return setError("Enter a price above ₦0.");
    if (!Number.isInteger(quantity) || quantity < 0) return setError("Stock must be a whole number.");
    setBusy(true);
    try {
      // Added as "active" so the agent can sell it straight away (the agent ignores drafts).
      const product = await api<Added>(`/businesses/${business.id}/products`, {
        method: "POST",
        json: { name: form.name.trim(), price_kobo: nairaToKobo(price), quantity, category: form.category, status: "active" },
      });
      setAdded([product, ...added]);
      setForm({ ...form, name: "", price: "", quantity: "1" });
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <StepCard
      title="Add your products"
      text="The agent only quotes prices from this list. Add a few now; you can add the rest later."
      footer={
        <>
          {added.length === 0 && (
            <button type="button" onClick={onNext} className={buttonClass.secondary}>
              Skip for now
            </button>
          )}
          <button type="button" onClick={onNext} disabled={added.length === 0} className={buttonClass.primary}>
            Continue
          </button>
        </>
      }
    >
      <form onSubmit={add} noValidate className="space-y-4">
        <label className="block text-sm font-medium text-ink">
          Product name
          <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className={inputClass} />
        </label>
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="block text-sm font-medium text-ink">
            Price (₦)
            <input inputMode="decimal" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} className={inputClass} />
          </label>
          <label className="block text-sm font-medium text-ink">
            In stock
            <input inputMode="numeric" value={form.quantity} onChange={(e) => setForm({ ...form, quantity: e.target.value })} className={inputClass} />
          </label>
          <label className="block text-sm font-medium text-ink">
            Category
            <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className={inputClass}>
              {CATEGORIES.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
        </div>
        {error && <Message error>{error}</Message>}
        <button type="submit" disabled={busy} className={buttonClass.secondary}>
          {busy ? "Adding…" : "Add product"}
        </button>
      </form>

      {added.length > 0 && (
        <ul className="mt-6 divide-y divide-line rounded-xl border border-line" aria-label="Products added">
          {added.map((p) => (
            <li key={p.id} className="flex items-center justify-between px-4 py-3 text-sm">
              <span className="font-medium text-ink">{p.name}</span>
              <span className="text-slate">{naira(p.price_kobo)}</span>
            </li>
          ))}
        </ul>
      )}
      <p className="mt-6 text-sm text-slate">
        Have your products in a spreadsheet?{" "}
        <Link href={businessPath(business.id, "products")} className="font-medium text-coral">
          Upload it on the Products page
        </Link>{" "}
        after setup.
      </p>
    </StepCard>
  );
}

// ---- Step 4: the agent -------------------------------------------------------

const TONES = [
  { value: "Friendly and warm, short replies, the odd emoji.", label: "Friendly" },
  { value: "Professional and polite, clear and to the point, no emojis.", label: "Professional" },
];

function rememberedPlan() {
  try {
    return plans.find((p) => p.tier === localStorage.getItem("forr_signup_plan") && p.tier !== "free") ?? null;
  } catch {
    return null;
  }
}

export function AgentStep({ business }: { business: Business }) {
  const router = useRouter();
  const [knowledge, setKnowledge] = useState({ delivery_fee: "", return_policy: "", business_hours: "" });
  const [tone, setTone] = useState(TONES[0].value);
  const [custom, setCustom] = useState(false);
  const [enabled, setEnabled] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [plan] = useState(rememberedPlan);

  async function finish(e: React.FormEvent) {
    e.preventDefault();
    if (!tone.trim()) return setError("Describe how the agent should sound, or pick Friendly or Professional.");
    setBusy(true);
    setError("");
    try {
      await api(`/businesses/${business.id}/agent-config`, { method: "PUT", json: { agent_knowledge: knowledge, agent_tone: tone.trim() } });
      await api(`/businesses/${business.id}/agent-mode`, { method: "PUT", json: { agent_enabled: enabled } });
      try {
        localStorage.removeItem("forr_signup_plan");
      } catch {
        // Nothing to clean up if storage is blocked.
      }
      router.push(businessPath(business.id));
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  const fact = (key: keyof typeof knowledge, label: string, placeholder: string) => (
    <label className="block text-sm font-medium text-ink">
      {label}
      <input value={knowledge[key]} onChange={(e) => setKnowledge({ ...knowledge, [key]: e.target.value })} placeholder={placeholder} className={inputClass} />
    </label>
  );

  return (
    <form onSubmit={finish}>
      <StepCard
        title="Set up your AI agent"
        text="These facts answer the questions customers ask most. Leave any blank and the agent hands those questions to you."
        footer={
          <button type="submit" disabled={busy} className={buttonClass.primary}>
            {busy ? "Saving…" : "Finish setup"}
          </button>
        }
      >
        <div className="space-y-4">
          {fact("delivery_fee", "Delivery fees", "e.g. ₦1,500 within Lagos, ₦3,000 elsewhere")}
          {fact("return_policy", "Returns", "e.g. Unused items can be exchanged within 7 days")}
          {fact("business_hours", "Opening hours", "e.g. Monday to Saturday, 9am to 6pm")}
        </div>

        <fieldset className="mt-8">
          <legend className="text-sm font-medium text-ink">How should the agent sound?</legend>
          <div className="mt-2 flex flex-wrap gap-2">
            {TONES.map((t) => (
              <button
                key={t.label}
                type="button"
                aria-pressed={!custom && tone === t.value}
                onClick={() => {
                  setCustom(false);
                  setTone(t.value);
                }}
                className={`rounded-lg border px-4 py-2 text-sm font-medium ${!custom && tone === t.value ? "border-ink bg-ink text-white" : "border-line text-ink hover:border-ink"}`}
              >
                {t.label}
              </button>
            ))}
            <button
              type="button"
              aria-pressed={custom}
              onClick={() => {
                setCustom(true);
                setTone("");
              }}
              className={`rounded-lg border px-4 py-2 text-sm font-medium ${custom ? "border-ink bg-ink text-white" : "border-line text-ink hover:border-ink"}`}
            >
              My own words
            </button>
          </div>
          {custom && (
            <textarea
              value={tone}
              onChange={(e) => setTone(e.target.value)}
              rows={3}
              placeholder="e.g. Chatty and fun, call customers 'Chief', keep replies under three lines."
              className={inputClass}
              aria-label="Describe the agent's tone"
            />
          )}
        </fieldset>

        <label className="mt-8 flex items-center justify-between gap-4 rounded-xl border border-line p-4">
          <span>
            <span className="block text-sm font-semibold text-ink">Turn the agent on</span>
            <span className="block text-sm text-slate">It starts answering new messages straight away.</span>
          </span>
          <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} className="h-5 w-5 rounded border-line text-coral focus:ring-coral" />
        </label>

        {plan && (
          <p className="mt-6 rounded-lg bg-mist px-4 py-3 text-sm text-ink">
            You chose {plan.name} ({plan.price} a month) on the pricing page. You&apos;re on Free for now; upgrade any time in Billing.
          </p>
        )}
        {error && <Message error>{error}</Message>}
      </StepCard>
    </form>
  );
}
