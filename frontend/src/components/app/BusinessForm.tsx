"use client";

import { useState } from "react";
import { api, errorText } from "@/lib/api";
import type { Business } from "@/lib/types";
import { buttonClass, inputClass } from "./ui";

// Add business, onboarding step 1 and Business settings (Site Blueprint page cards).

const sizes = [
  { value: "1-10", label: "1–10 people" },
  { value: "11-50", label: "11–50 people" },
  { value: "51-200", label: "51–200 people" },
  { value: "200+", label: "200+ people" },
];
const serviceModes = [
  { value: "physical-only", label: "In person (shop or premises)" },
  { value: "online-remote-only", label: "Online or remote only" },
  { value: "both", label: "Both" },
];
const typeSuggestions = ["Retail & fashion", "Food & restaurants", "Beauty & wellness", "Electronics & gadgets", "Services", "Other"];

type Fields = { name: string; business_type: string; description: string; address: string; size: string; service_mode: string };
const empty: Fields = { name: "", business_type: "", description: "", address: "", size: "1-10", service_mode: "physical-only" };

export default function BusinessForm({
  submitLabel,
  onCreated,
  existing,
}: {
  submitLabel: string;
  onCreated: (b: Business) => void;
  /** When given, the form edits this business instead of creating one. */
  existing?: Business;
}) {
  const [fields, setFields] = useState<Fields>(
    existing
      ? {
          name: existing.name,
          business_type: existing.business_type,
          description: existing.description ?? "",
          address: existing.address,
          size: existing.size,
          service_mode: existing.service_mode,
        }
      : empty,
  );
  const [errors, setErrors] = useState<Partial<Record<keyof Fields, string>>>({});
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");

  const set = (key: keyof Fields) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => {
    setFields({ ...fields, [key]: e.target.value });
    setErrors({ ...errors, [key]: undefined });
  };

  function validate() {
    const next: typeof errors = {};
    if (!fields.name.trim()) next.name = "Give your business a name.";
    if (!fields.business_type.trim()) next.business_type = "Say what kind of business it is.";
    if (!fields.address.trim()) next.address = "Add an address or area, e.g. Bodija, Ibadan.";
    setErrors(next);
    return Object.keys(next).length === 0;
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setFormError("");
    if (!validate()) return;
    setBusy(true);
    try {
      const body = {
        ...fields,
        name: fields.name.trim(),
        business_type: fields.business_type.trim(),
        address: fields.address.trim(),
        description: fields.description.trim() || null,
      };
      const business = existing
        ? await api<Business>(`/businesses/${existing.id}`, { method: "PUT", json: body })
        : await api<Business>("/businesses", { method: "POST", json: { ...body, integration_types: [] } });
      onCreated(business);
      if (existing) setBusy(false);
    } catch (err) {
      setFormError(errorText(err));
      setBusy(false);
    }
  }

  const error = (key: keyof Fields) =>
    errors[key] && (
      <span id={`${key}-error`} className="mt-1 block text-xs text-error">
        {errors[key]}
      </span>
    );

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-5">
      {formError && (
        <p className="rounded-lg bg-error-container px-4 py-3 text-sm text-error" role="alert">
          {formError}
        </p>
      )}
      <label className="block text-sm font-medium text-ink">
        Business name
        <input value={fields.name} onChange={set("name")} maxLength={100} className={inputClass} aria-invalid={!!errors.name} aria-describedby="name-error" />
        {error("name")}
      </label>
      <label className="block text-sm font-medium text-ink">
        Type of business
        <input
          value={fields.business_type}
          onChange={set("business_type")}
          list="business-types"
          placeholder="e.g. Retail & fashion"
          className={inputClass}
          aria-invalid={!!errors.business_type}
          aria-describedby="business_type-error"
        />
        <datalist id="business-types">
          {typeSuggestions.map((t) => (
            <option key={t} value={t} />
          ))}
        </datalist>
        {error("business_type")}
      </label>
      <label className="block text-sm font-medium text-ink">
        What you sell <span className="font-normal text-slate">(optional)</span>
        <textarea value={fields.description} onChange={set("description")} rows={3} maxLength={500} className={inputClass} placeholder="A sentence or two about your business." />
      </label>
      <label className="block text-sm font-medium text-ink">
        Address or area
        <input value={fields.address} onChange={set("address")} className={inputClass} aria-invalid={!!errors.address} aria-describedby="address-error" />
        {error("address")}
      </label>
      <div className="grid gap-5 sm:grid-cols-2">
        <label className="block text-sm font-medium text-ink">
          Team size
          <select value={fields.size} onChange={set("size")} className={inputClass}>
            {sizes.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
        <label className="block text-sm font-medium text-ink">
          How you serve customers
          <select value={fields.service_mode} onChange={set("service_mode")} className={inputClass}>
            {serviceModes.map((s) => (
              <option key={s.value} value={s.value}>
                {s.label}
              </option>
            ))}
          </select>
        </label>
      </div>
      <button type="submit" disabled={busy} className={`${buttonClass.primary} w-full py-3 sm:w-auto`}>
        {busy ? (existing ? "Saving…" : "Creating…") : submitLabel}
      </button>
    </form>
  );
}
