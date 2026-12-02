"use client";

import { useState } from "react";
import { buttonClass, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { CATEGORIES, draftProblems, draftToPayload, koboToNairaInput, type Product, type ProductDraft } from "@/lib/catalogue";

/** Add or edit one product (the side panel on the Products page). */
export default function ProductForm({
  businessId,
  product,
  onSaved,
}: {
  businessId: string;
  product: Product | null;
  onSaved: (p: Product) => void;
}) {
  const [draft, setDraft] = useState<ProductDraft>({
    name: product?.name ?? "",
    price: product ? koboToNairaInput(product.price_kobo) : "",
    quantity: product ? String(product.quantity) : "1",
    category: product?.category ?? CATEGORIES[0],
    description: product?.description ?? "",
  });
  const [active, setActive] = useState(product ? product.status === "active" : true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = (key: keyof ProductDraft) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setDraft({ ...draft, [key]: e.target.value });

  async function save(e: React.FormEvent) {
    e.preventDefault();
    const problems = draftProblems(draft);
    if (problems.length) return setError(problems.join(". ") + ".");
    setBusy(true);
    setError("");
    try {
      const body = draftToPayload(draft, active ? "active" : "draft");
      const saved = product
        ? await api<Product>(`/businesses/${businessId}/products/${product.id}`, { method: "PUT", json: body })
        : await api<Product>(`/businesses/${businessId}/products`, { method: "POST", json: body });
      onSaved(saved);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  const categories = CATEGORIES.includes(draft.category) ? CATEGORIES : [draft.category, ...CATEGORIES];

  return (
    <form onSubmit={save} noValidate className="space-y-4">
      <label className="block text-sm font-medium text-ink">
        Name
        <input value={draft.name} onChange={set("name")} className={inputClass} autoFocus />
      </label>
      <div className="grid grid-cols-2 gap-4">
        <label className="block text-sm font-medium text-ink">
          Price (₦)
          <input inputMode="decimal" value={draft.price} onChange={set("price")} className={inputClass} />
        </label>
        <label className="block text-sm font-medium text-ink">
          In stock
          <input inputMode="numeric" value={draft.quantity} onChange={set("quantity")} className={inputClass} />
        </label>
      </div>
      <label className="block text-sm font-medium text-ink">
        Category
        <select value={draft.category} onChange={set("category")} className={inputClass}>
          {categories.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </label>
      <label className="block text-sm font-medium text-ink">
        Description <span className="font-normal text-slate">(optional)</span>
        <textarea value={draft.description} onChange={set("description")} rows={3} className={inputClass} placeholder="Sizes, colours, what's included…" />
      </label>
      <label className="flex items-start gap-3 rounded-xl border border-line p-4">
        <input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} className="mt-0.5 rounded border-line text-coral focus:ring-coral" />
        <span>
          <span className="block text-sm font-semibold text-ink">Agent can sell this</span>
          <span className="block text-xs text-slate">Untick to keep it as a draft the agent won&apos;t mention.</span>
        </span>
      </label>
      {error && (
        <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" disabled={busy} className={`${buttonClass.primary} w-full py-3`}>
        {busy ? "Saving…" : product ? "Save changes" : "Add product"}
      </button>
    </form>
  );
}
