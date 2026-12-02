"use client";

import { useCallback, useEffect, useState } from "react";
import { Landmark } from "lucide-react";
import { buttonClass, Card, inputClass, Skeleton } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { useLoad } from "@/lib/useLoad";

type Payout = { connected: boolean; bank_name: string | null; account_name: string | null; account_last4: string | null };
type Bank = { name: string; code: string };

/** The bank account customer payments settle to (Paystack subaccount). */
export default function PayoutAccount({ businessId }: { businessId: string }) {
  const [state, reload] = useLoad(useCallback(() => api<Payout>(`/businesses/${businessId}/payout`), [businessId]));
  const [editing, setEditing] = useState(false);

  if (state.status === "loading") return <Skeleton className="h-28" />;
  if (state.status === "error") return <Card className="p-5 text-sm text-error">{state.message}</Card>;
  const p = state.data;

  return (
    <Card className="p-5">
      <div className="flex flex-wrap items-start gap-3">
        <Landmark className="h-6 w-6 text-coral" aria-hidden />
        <div className="min-w-0 flex-1">
          <h2 className="font-semibold text-ink">Where customer payments go</h2>
          {p.connected && !editing ? (
            <p className="mt-1 text-sm text-ink">
              {p.account_name} · {p.bank_name} · ending {p.account_last4}
            </p>
          ) : (
            <p className="mt-1 text-sm text-slate">
              {p.connected ? "Enter the new account." : "Add your bank account. Until you do, the agent can't send checkout links."}
            </p>
          )}
          <p className="mt-1 text-xs text-slate">Forr takes nothing from your sales. Paystack&apos;s fee (1.5% + ₦100, capped at ₦2,000) comes out of each payment.</p>
        </div>
        {p.connected && !editing && (
          <button type="button" onClick={() => setEditing(true)} className={buttonClass.secondary}>
            Change account
          </button>
        )}
      </div>
      {(!p.connected || editing) && (
        <BankForm
          businessId={businessId}
          onCancel={p.connected ? () => setEditing(false) : undefined}
          onSaved={() => {
            setEditing(false);
            reload();
          }}
        />
      )}
    </Card>
  );
}

function BankForm({ businessId, onSaved, onCancel }: { businessId: string; onSaved: () => void; onCancel?: () => void }) {
  const [banks, setBanks] = useState<Bank[] | null>(null);
  const [bankCode, setBankCode] = useState("");
  const [number, setNumber] = useState("");
  const [resolved, setResolved] = useState<string | null>(null);
  const [busy, setBusy] = useState<"checking" | "saving" | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api<Bank[]>("/businesses/banks").then(
      // Paystack's list repeats some banks (same code and name); show each once.
      (list) => setBanks(list.filter((b, i) => list.findIndex((x) => x.code === b.code && x.name === b.name) === i)),
      (err) => setError(errorText(err)),
    );
  }, []);

  async function check(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setResolved(null);
    if (!/^\d{10}$/.test(number)) return setError("Enter the 10-digit account number.");
    setBusy("checking");
    try {
      const res = await api<{ account_name: string }>(`/businesses/banks/resolve?account_number=${number}&bank_code=${encodeURIComponent(bankCode)}`);
      setResolved(res.account_name);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  }

  async function save() {
    if (!resolved) return;
    setBusy("saving");
    setError("");
    try {
      const bank = banks?.find((b) => b.code === bankCode);
      await api(`/businesses/${businessId}/subaccount`, {
        method: "POST",
        json: { bank_code: bankCode, account_number: number, account_name: resolved, bank_name: bank?.name ?? "" },
      });
      onSaved();
    } catch (err) {
      setError(errorText(err));
      setBusy(null);
    }
  }

  return (
    <form onSubmit={check} className="mt-5 grid gap-4 border-t border-line pt-5 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
      <label className="block text-sm font-medium text-ink">
        Bank
        <select
          value={bankCode}
          onChange={(e) => {
            setBankCode(e.target.value);
            setResolved(null);
          }}
          required
          disabled={!banks}
          className={inputClass}
        >
          <option value="">{banks ? "Choose your bank" : "Loading banks…"}</option>
          {banks?.map((b) => (
            <option key={`${b.code}-${b.name}`} value={b.code}>
              {b.name}
            </option>
          ))}
        </select>
      </label>
      <label className="block text-sm font-medium text-ink">
        Account number
        <input
          value={number}
          onChange={(e) => {
            setNumber(e.target.value.replace(/\D/g, "").slice(0, 10));
            setResolved(null);
          }}
          inputMode="numeric"
          placeholder="10 digits"
          className={inputClass}
        />
      </label>
      <button type="submit" disabled={!bankCode || number.length !== 10 || busy !== null} className={buttonClass.secondary}>
        {busy === "checking" ? "Checking…" : "Check account"}
      </button>
      {resolved && (
        <div className="flex flex-wrap items-center gap-3 rounded-lg bg-sky-tint px-4 py-3 sm:col-span-3">
          <p className="flex-1 text-sm text-ink">
            Account name: <span className="font-semibold">{resolved}</span>. Is this you?
          </p>
          <button type="button" onClick={save} disabled={busy !== null} className={buttonClass.primary}>
            {busy === "saving" ? "Saving…" : "Yes, use this account"}
          </button>
        </div>
      )}
      {error && (
        <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error sm:col-span-3" role="alert">
          {error}
        </p>
      )}
      {onCancel && (
        <button type="button" onClick={onCancel} className="justify-self-start text-sm font-medium text-slate hover:text-ink sm:col-span-3">
          Cancel
        </button>
      )}
    </form>
  );
}
