"use client";

import Link from "next/link";
import { useState } from "react";
import { buttonClass, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";

// Connect forms used by the Channels page and onboarding.

function ErrorLine({ text }: { text: string }) {
  return (
    <p className="mt-3 rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
      {text}
    </p>
  );
}

export function TelegramForm({ businessId, onConnected }: { businessId: string; onConnected: () => void }) {
  const [token, setToken] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function connect(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`/businesses/${businessId}/integrations/telegram`, { method: "POST", json: { token: token.trim() } });
      onConnected();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={connect}>
      <ol className="list-decimal space-y-1 pl-5 text-sm text-slate">
        <li>In Telegram, open @BotFather and send /newbot.</li>
        <li>Pick a name, then a username ending in &ldquo;bot&rdquo;.</li>
        <li>Copy the token BotFather sends and paste it here.</li>
      </ol>
      <label className="mt-4 block text-sm font-medium text-ink">
        Bot token
        <input value={token} onChange={(e) => setToken(e.target.value)} required placeholder="123456789:ABCdef…" autoComplete="off" className={inputClass} />
      </label>
      {error && <ErrorLine text={error} />}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button type="submit" disabled={busy || !token.trim()} className={buttonClass.primary}>
          {busy ? "Checking with Telegram…" : "Connect Telegram"}
        </button>
        <Link href="/resources/help/connect-telegram" target="_blank" className="text-sm font-medium text-coral">
          Full guide
        </Link>
      </div>
    </form>
  );
}

export function WhatsAppForm({ businessId, onConnected }: { businessId: string; onConnected: () => void }) {
  const [sid, setSid] = useState("");
  const [token, setToken] = useState("");
  const [number, setNumber] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function connect(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`/businesses/${businessId}/integrations/whatsapp`, {
        method: "POST",
        json: { twilio_sid: sid.trim(), twilio_auth_token: token.trim(), twilio_phone_number: number.trim() || null },
      });
      onConnected();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={connect}>
      <p className="text-sm text-slate">From your Twilio console. Forr checks them with Twilio before saving.</p>
      <div className="mt-4 grid gap-3 sm:grid-cols-2">
        <label className="block text-sm font-medium text-ink">
          Account SID
          <input value={sid} onChange={(e) => setSid(e.target.value)} required autoComplete="off" placeholder="AC…" className={inputClass} />
        </label>
        <label className="block text-sm font-medium text-ink">
          Auth Token
          <input type="password" value={token} onChange={(e) => setToken(e.target.value)} required autoComplete="off" className={inputClass} />
        </label>
      </div>
      <label className="mt-3 block text-sm font-medium text-ink">
        Your Twilio WhatsApp number
        <input value={number} onChange={(e) => setNumber(e.target.value)} inputMode="tel" placeholder="+14155238886" className={inputClass} />
        <span className="mt-1 block text-xs font-normal text-slate">The number customers message, so your replies come from it. The sandbox number is +1 415 523 8886.</span>
      </label>
      {error && <ErrorLine text={error} />}
      <div className="mt-3 flex flex-wrap items-center gap-3">
        <button type="submit" disabled={busy || !sid.trim() || !token.trim()} className={buttonClass.primary}>
          {busy ? "Checking with Twilio…" : "Connect WhatsApp"}
        </button>
        <Link href="/resources/help/connect-whatsapp" target="_blank" className="text-sm font-medium text-coral">
          Full guide
        </Link>
      </div>
    </form>
  );
}
