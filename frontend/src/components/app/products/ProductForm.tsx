"use client";

import { useEffect, useMemo, useState } from "react";
import { ImagePlus } from "lucide-react";
import { buttonClass, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { CATEGORIES, draftProblems, draftToPayload, koboToNairaInput, photoUrl, type Product, type ProductDraft } from "@/lib/catalogue";

const MAX_PHOTO_MB = 10;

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
  // Once a new product is created it is edited from then on, so a failed photo upload can be retried without a duplicate.
  const [saved, setSaved] = useState<Product | null>(product);
  const [photo, setPhoto] = useState<File | null>(null);
  const [removePhoto, setRemovePhoto] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const preview = useMemo(() => (photo ? URL.createObjectURL(photo) : null), [photo]);
  useEffect(() => () => void (preview && URL.revokeObjectURL(preview)), [preview]);
  const shownPhoto = preview ?? (saved?.photo_id && !removePhoto ? photoUrl(saved.photo_id) : null);

  const set = (key: keyof ProductDraft) => (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
    setDraft({ ...draft, [key]: e.target.value });

  function pick(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    if (!file.type.startsWith("image/")) return setError("Choose a photo (JPG, PNG or WebP).");
    if (file.size > MAX_PHOTO_MB * 1024 * 1024) return setError(`That photo is over ${MAX_PHOTO_MB} MB. Choose a smaller one.`);
    setError("");
    setPhoto(file);
    setRemovePhoto(false);
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    const problems = draftProblems(draft);
    if (problems.length) return setError(problems.join(". ") + ".");
    setBusy(true);
    setError("");
    try {
      const body = draftToPayload(draft, active ? "active" : "draft");
      let result = saved
        ? await api<Product>(`/businesses/${businessId}/products/${saved.id}`, { method: "PUT", json: body })
        : await api<Product>(`/businesses/${businessId}/products`, { method: "POST", json: body });
      setSaved(result);
      const photoPath = `/businesses/${businessId}/products/${result.id}/photo`;
      if (photo) {
        const form = new FormData();
        form.append("file", photo);
        result = await api<Product>(photoPath, { method: "PUT", body: form });
      } else if (removePhoto && result.photo_id) {
        result = await api<Product>(photoPath, { method: "DELETE" });
      }
      onSaved(result);
    } catch (err) {
      setError(errorText(err));
      setBusy(false);
    }
  }

  const categories = CATEGORIES.includes(draft.category) ? CATEGORIES : [draft.category, ...CATEGORIES];

  return (
    <form onSubmit={save} noValidate className="space-y-4">
      <div>
        <p className="text-sm font-medium text-ink">
          Photo <span className="font-normal text-slate">(optional)</span>
        </p>
        <div className="mt-1 flex items-center gap-4">
          {shownPhoto ? (
            // eslint-disable-next-line @next/next/no-img-element -- served by the backend, already resized
            <img src={shownPhoto} alt="" className="h-20 w-20 rounded-lg border border-line object-cover" />
          ) : (
            <span className="flex h-20 w-20 items-center justify-center rounded-lg border border-dashed border-line text-slate">
              <ImagePlus className="h-6 w-6" aria-hidden />
            </span>
          )}
          <div className="flex flex-col items-start gap-1">
            <label className={`${buttonClass.secondary} cursor-pointer`}>
              {shownPhoto ? "Change photo" : "Add photo"}
              <input type="file" accept="image/*" onChange={pick} className="sr-only" />
            </label>
            {shownPhoto && (
              <button
                type="button"
                onClick={() => {
                  setPhoto(null);
                  setRemovePhoto(true);
                }}
                className="text-xs font-medium text-slate hover:text-error"
              >
                Remove photo
              </button>
            )}
          </div>
        </div>
        <p className="mt-1 text-xs text-slate">The agent sends this when a customer asks to see the product.</p>
      </div>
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
