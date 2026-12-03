"use client";

import { useParams } from "next/navigation";
import { useCallback, useMemo, useState } from "react";
import { Package, Pencil, Plus, Search, Trash2, Upload } from "lucide-react";
import Dialog from "@/components/app/Dialog";
import ProductForm from "@/components/app/products/ProductForm";
import ProductUpload from "@/components/app/products/ProductUpload";
import { Badge, buttonClass, Card, EmptyState, ErrorState, LoadingCards, NotFoundState, PageHeader } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { photoUrl, type Product } from "@/lib/catalogue";
import { naira } from "@/lib/format";
import { useLoad } from "@/lib/useLoad";

type Panel = { kind: "add" } | { kind: "edit"; product: Product } | { kind: "upload" } | { kind: "delete"; product: Product } | null;

export default function ProductsPage() {
  const { id } = useParams<{ id: string }>();
  const [state, reload] = useLoad(useCallback(() => api<Product[]>(`/businesses/${id}/products`), [id]));
  const [panel, setPanel] = useState<Panel>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [notice, setNotice] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [deleteError, setDeleteError] = useState("");

  const products = useMemo(() => (state.status === "ready" ? state.data : []), [state]);
  const categories = useMemo(() => [...new Set(products.map((p) => p.category))].sort(), [products]);
  const shown = products.filter(
    (p) => (!category || p.category === category) && `${p.name} ${p.description ?? ""}`.toLowerCase().includes(query.trim().toLowerCase()),
  );

  const done = (message: string) => {
    setPanel(null);
    setNotice(message);
    reload();
  };

  async function confirmDelete(product: Product) {
    setDeleting(true);
    setDeleteError("");
    try {
      await api(`/businesses/${id}/products/${product.id}`, { method: "DELETE" });
      done(`Deleted ${product.name}.`);
    } catch (err) {
      setDeleteError(errorText(err));
    } finally {
      setDeleting(false);
    }
  }

  const actions = (
    <div className="flex gap-2">
      <button type="button" onClick={() => setPanel({ kind: "upload" })} className={buttonClass.secondary}>
        <Upload className="h-4 w-4" aria-hidden /> Upload a file
      </button>
      <button type="button" onClick={() => setPanel({ kind: "add" })} className={buttonClass.primary}>
        <Plus className="h-4 w-4" aria-hidden /> Add product
      </button>
    </div>
  );

  return (
    <div className="mx-auto w-full max-w-6xl space-y-6">
      <PageHeader title="Products" subtitle="The agent quotes prices and stock only from this list." action={state.status === "ready" && products.length > 0 ? actions : undefined} />
      {notice && (
        <p className="rounded-lg bg-sky-tint px-4 py-3 text-sm text-ink" role="status">
          {notice}
        </p>
      )}

      {state.status === "loading" ? (
        <LoadingCards count={3} />
      ) : state.status === "error" ? (
        state.notFound ? <NotFoundState what="business" /> : <ErrorState message={state.message} onRetry={reload} />
      ) : products.length === 0 ? (
        <EmptyState
          icon={<Package className="h-8 w-8" aria-hidden />}
          title="Add your first product"
          text="Add products one by one, or upload the list you already have as a CSV or Excel file."
          action={actions}
        />
      ) : (
        <Card>
          <div className="flex flex-wrap gap-3 border-b border-line p-4">
            <label className="relative min-w-[12rem] flex-1">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate" aria-hidden />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search products"
                aria-label="Search products"
                className="w-full rounded-lg border-line py-2 pl-9 text-sm focus:border-coral focus:ring-coral"
              />
            </label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} aria-label="Filter by category" className="rounded-lg border-line text-sm focus:border-coral focus:ring-coral">
              <option value="">All categories</option>
              {categories.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </div>
          {shown.length === 0 ? (
            <p className="px-4 py-10 text-center text-sm text-slate">No products match your search.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[40rem] text-left text-sm">
                <thead className="text-xs text-slate">
                  <tr className="border-b border-line">
                    <th className="px-4 py-3 font-medium">Name</th>
                    <th className="px-4 py-3 font-medium">Price</th>
                    <th className="px-4 py-3 font-medium">Stock</th>
                    <th className="px-4 py-3 font-medium">Category</th>
                    <th className="px-4 py-3 font-medium">Status</th>
                    <th className="px-4 py-3">
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {shown.map((p) => (
                    <tr key={p.id} className="hover:bg-warm/60">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-3">
                          {p.photo_id ? (
                            // eslint-disable-next-line @next/next/no-img-element -- served by the backend, already resized
                            <img src={photoUrl(p.photo_id)} alt="" className="h-10 w-10 shrink-0 rounded-md border border-line object-cover" loading="lazy" />
                          ) : (
                            <span className="h-10 w-10 shrink-0 rounded-md border border-dashed border-line" title="No photo" />
                          )}
                          <span className="min-w-0">
                            <span className="block font-medium text-ink">{p.name}</span>
                            {p.description && <span className="block max-w-xs truncate text-xs text-slate">{p.description}</span>}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-ink">{naira(p.price_kobo)}</td>
                      <td className="px-4 py-3">{p.quantity > 0 ? <span className="text-ink">{p.quantity}</span> : <Badge tone="attention">Out of stock</Badge>}</td>
                      <td className="px-4 py-3 text-slate">{p.category}</td>
                      <td className="px-4 py-3">{p.status === "active" ? <Badge tone="ok">Agent can sell</Badge> : <Badge>Draft</Badge>}</td>
                      <td className="px-4 py-3">
                        <div className="flex justify-end gap-1">
                          <button type="button" onClick={() => setPanel({ kind: "edit", product: p })} className="rounded-lg p-2 text-slate hover:bg-mist hover:text-ink" aria-label={`Edit ${p.name}`}>
                            <Pencil className="h-4 w-4" />
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setDeleteError("");
                              setPanel({ kind: "delete", product: p });
                            }}
                            className="rounded-lg p-2 text-slate hover:bg-mist hover:text-error"
                            aria-label={`Delete ${p.name}`}
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      <Dialog open={panel?.kind === "add" || panel?.kind === "edit"} onClose={() => setPanel(null)} title={panel?.kind === "edit" ? "Edit product" : "Add product"} side>
        {(panel?.kind === "add" || panel?.kind === "edit") && (
          <ProductForm
            key={panel.kind === "edit" ? panel.product.id : "new"}
            businessId={id}
            product={panel.kind === "edit" ? panel.product : null}
            onSaved={(p) => done(panel.kind === "edit" ? `Saved ${p.name}.` : `Added ${p.name}.`)}
          />
        )}
      </Dialog>

      <Dialog open={panel?.kind === "upload"} onClose={() => setPanel(null)} title="Upload products" wide>
        {panel?.kind === "upload" && <ProductUpload businessId={id} onImported={(n) => done(`Imported ${n} product${n === 1 ? "" : "s"}.`)} />}
      </Dialog>

      <Dialog open={panel?.kind === "delete"} onClose={() => setPanel(null)} title="Delete product?">
        {panel?.kind === "delete" && (
          <div className="space-y-4">
            <p className="text-sm text-ink">
              <span className="font-semibold">{panel.product.name}</span> will be removed and the agent will stop offering it. This can&apos;t be undone.
            </p>
            {deleteError && (
              <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
                {deleteError}
              </p>
            )}
            <div className="flex justify-end gap-3">
              <button type="button" onClick={() => setPanel(null)} className={buttonClass.secondary}>
                Keep it
              </button>
              <button type="button" disabled={deleting} onClick={() => confirmDelete(panel.product)} className="inline-flex items-center rounded-lg bg-error px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">
                {deleting ? "Deleting…" : "Delete product"}
              </button>
            </div>
          </div>
        )}
      </Dialog>
    </div>
  );
}
