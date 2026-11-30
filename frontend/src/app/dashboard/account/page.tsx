"use client";

import { useCallback, useState } from "react";
import { buttonClass, Card, ErrorState, inputClass, PageHeader, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";

// Site Blueprint: Account card (Profile, Security, Notifications).

type Me = { name: string; email: string };
type Tab = "profile" | "security" | "notifications";
const TABS: { key: Tab; label: string }[] = [
  { key: "profile", label: "Profile" },
  { key: "security", label: "Security" },
  { key: "notifications", label: "Notifications" },
];

export default function AccountPage() {
  const [state, reload] = useLoad(useCallback(() => api<Me>("/users/me"), []));
  const [tab, setTab] = useState<Tab>("profile");

  return (
    <div className="mx-auto w-full max-w-3xl space-y-6">
      <PageHeader title="Account" subtitle="Your own details. Business details are in each business's Settings." />
      <div className="flex gap-1 border-b border-line" role="tablist" aria-label="Account sections">
        {TABS.map((t) => (
          <button
            key={t.key}
            type="button"
            role="tab"
            aria-selected={tab === t.key}
            onClick={() => setTab(t.key)}
            className={`-mb-px border-b-2 px-4 py-2 text-sm font-medium ${tab === t.key ? "border-coral text-ink" : "border-transparent text-slate hover:text-ink"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      {state.status === "loading" ? (
        <Skeleton className="h-64" />
      ) : state.status === "error" ? (
        <ErrorState message={state.message} onRetry={reload} />
      ) : tab === "profile" ? (
        <Profile me={state.data} onSaved={reload} />
      ) : tab === "security" ? (
        <Security />
      ) : (
        <NotificationSettings email={state.data.email} />
      )}
    </div>
  );
}

function Message({ ok, text }: { ok: boolean; text: string }) {
  return (
    <p className={`rounded-lg px-3 py-2 text-sm ${ok ? "bg-sky-tint text-ink" : "bg-error-container text-error"}`} role={ok ? "status" : "alert"}>
      {text}
    </p>
  );
}

function Profile({ me, onSaved }: { me: Me; onSaved: () => void }) {
  const [name, setName] = useState(me.name);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!name.trim()) return setMessage({ ok: false, text: "Your name can't be empty." });
    setBusy(true);
    setMessage(null);
    try {
      await api("/users/me", { method: "PUT", json: { name: name.trim() } });
      setMessage({ ok: true, text: "Saved." });
      onSaved();
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <form onSubmit={save} className="space-y-5">
        <label className="block text-sm font-medium text-ink">
          Name
          <input value={name} onChange={(e) => setName(e.target.value)} maxLength={100} autoComplete="name" className={inputClass} />
        </label>
        <div>
          <p className="text-sm font-medium text-ink">Email</p>
          <p className="mt-1 text-sm text-ink">{me.email}</p>
          <p className="mt-1 text-xs text-slate">You log in with this address. To change it, contact us through the Help centre for now.</p>
        </div>
        {message && <Message {...message} />}
        <button type="submit" disabled={busy || name.trim() === me.name} className={buttonClass.primary}>
          {busy ? "Saving…" : "Save"}
        </button>
      </form>
    </Card>
  );
}

function Security() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [repeat, setRepeat] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ ok: boolean; text: string } | null>(null);

  async function change(e: React.FormEvent) {
    e.preventDefault();
    setMessage(null);
    if (next.length < 8) return setMessage({ ok: false, text: "Your new password needs at least 8 characters." });
    if (next !== repeat) return setMessage({ ok: false, text: "The two new passwords don't match." });
    setBusy(true);
    try {
      await api("/users/me/password", { method: "POST", json: { current_password: current, new_password: next } });
      setCurrent("");
      setNext("");
      setRepeat("");
      setMessage({ ok: true, text: "Password changed. Use the new one next time you log in." });
    } catch (err) {
      setMessage({ ok: false, text: errorText(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="p-6">
      <form onSubmit={change} noValidate className="space-y-5">
        <h2 className="font-semibold text-ink">Change password</h2>
        <label className="block text-sm font-medium text-ink">
          Current password
          <input type="password" value={current} onChange={(e) => setCurrent(e.target.value)} autoComplete="current-password" className={inputClass} />
        </label>
        <div className="grid gap-5 sm:grid-cols-2">
          <label className="block text-sm font-medium text-ink">
            New password
            <input type="password" value={next} onChange={(e) => setNext(e.target.value)} autoComplete="new-password" className={inputClass} />
            <span className="mt-1 block text-xs font-normal text-slate">At least 8 characters.</span>
          </label>
          <label className="block text-sm font-medium text-ink">
            Repeat new password
            <input type="password" value={repeat} onChange={(e) => setRepeat(e.target.value)} autoComplete="new-password" className={inputClass} />
          </label>
        </div>
        {message && <Message {...message} />}
        <button type="submit" disabled={busy || !current || !next} className={buttonClass.primary}>
          {busy ? "Changing…" : "Change password"}
        </button>
      </form>
    </Card>
  );
}

/** What Forr notifies you about today. Settings to switch these on and off come later. */
function NotificationSettings({ email }: { email: string }) {
  const rows = [
    { what: "A business reaches its monthly conversation limit", how: `In the app and by email to ${email}` },
    { what: "A conversation needs you", how: "Marked “Needs you” in that business's Inbox" },
  ];
  return (
    <Card className="p-6">
      <h2 className="font-semibold text-ink">What we notify you about</h2>
      <ul className="mt-4 divide-y divide-line">
        {rows.map((r) => (
          <li key={r.what} className="py-3">
            <p className="text-sm font-medium text-ink">{r.what}</p>
            <p className="text-sm text-slate">{r.how}</p>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-xs text-slate">Choosing which of these you receive is coming in a later update.</p>
    </Card>
  );
}
