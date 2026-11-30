"use client";

import { useMemo, useState } from "react";
import { FileUp, Trash2 } from "lucide-react";
import { buttonClass, inputClass } from "@/components/app/ui";
import { api, errorText } from "@/lib/api";
import { draftProblems, draftToPayload, FIELDS, guessColumns, type FieldKey, type ProductDraft } from "@/lib/catalogue";

type Parsed = { headers: string[]; data: Record<string, unknown>[] };
const AI_READ = /\.(pdf|docx)$/i;

/** Upload a file → check what was read (fix or remove rows) → import (Site Blueprint: Products card). */
export default function ProductUpload({ businessId, onImported }: { businessId: string; onImported: (count: number) => void }) {
  const [file, setFile] = useState<File | null>(null);
  const [parsed, setParsed] = useState<Parsed | null>(null);
  const [columns, setColumns] = useState<Record<FieldKey, string> | null>(null);
  const [rows, setRows] = useState<ProductDraft[]>([]);
  // What the file reader produced, to measure how much the owner had to fix.
  const [original, setOriginal] = useState<ProductDraft[]>([]);
  const [active, setActive] = useState(true);
  const [busy, setBusy] = useState<"reading" | "importing" | null>(null);
  const [error, setError] = useState("");

  function buildRows(data: Parsed["data"], map: Record<FieldKey, string>) {
    const cell = (row: Record<string, unknown>, key: FieldKey) => (map[key] ? String(row[map[key]] ?? "").trim() : "");
    return data
      .map((row) => ({
        name: cell(row, "name"),
        price: cell(row, "price"),
        quantity: cell(row, "quantity") || "0",
        category: cell(row, "category") || "Other",
        description: cell(row, "description"),
      }))
      .filter((r) => r.name || r.price); // skip blank lines
  }

  async function read(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setBusy("reading");
    setError("");
    try {
      const form = new FormData();
      form.append("file", file);
      const result = await api<Parsed>(`/businesses/${businessId}/products/upload/parse`, { method: "POST", body: form });
      if (!result.data.length) throw new Error("We didn't find any products in that file.");
      const map = guessColumns(result.headers);
      setParsed(result);
      setColumns(map);
      const built = buildRows(result.data, map);
      setRows(built);
      setOriginal(built);
    } catch (err) {
      setError(errorText(err));
    } finally {
      setBusy(null);
    }
  }

  function remap(key: FieldKey, header: string) {
    if (!parsed || !columns) return;
    const next = { ...columns, [key]: header };
    setColumns(next);
    const built = buildRows(parsed.data, next);
    setRows(built);
    setOriginal(built);
  }

  const problems = useMemo(() => rows.map(draftProblems), [rows]);
  const ready = rows.filter((_, i) => problems[i].length === 0);

  async function importRows() {
    setBusy("importing");
    setError("");
    try {
      await api(`/businesses/${businessId}/products/bulk`, { method: "POST", json: ready.map((r) => draftToPayload(r, active ? "active" : "draft")) });
      const key = (r: ProductDraft) => JSON.stringify(r);
      const originals = new Set(original.map(key));
      api(`/businesses/${businessId}/products/import-stats`, {
        method: "POST",
        json: {
          file_type: (file?.name.split(".").pop() ?? "").toLowerCase().slice(0, 10),
          rows_read: original.length,
          rows_imported: ready.length,
          rows_edited: rows.filter((r) => !originals.has(key(r))).length,
          rows_removed: Math.max(0, original.length - rows.length),
        },
      }).catch(() => undefined);
      onImported(ready.length);
    } catch (err) {
      setError(errorText(err));
      setBusy(null);
    }
  }

  const errorBox = error && (
    <p className="rounded-lg bg-error-container px-3 py-2 text-sm text-error" role="alert">
      {error}
    </p>
  );

  if (!parsed || !columns) {
    return (
      <form onSubmit={read} className="space-y-4">
        <label className="flex cursor-pointer flex-col items-center gap-2 rounded-xl border-2 border-dashed border-line px-6 py-10 text-center hover:border-coral">
          <FileUp className="h-8 w-8 text-coral" aria-hidden />
          <span className="font-medium text-ink">{file ? file.name : "Choose a file"}</span>
          <span className="text-sm text-slate">CSV, Excel (.xlsx), PDF or Word (.docx), up to 5 MB</span>
          <input type="file" accept=".csv,.xlsx,.pdf,.docx" className="sr-only" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
        </label>
        {file && AI_READ.test(file.name) && <p className="text-sm text-slate">PDF and Word files are read by AI, which can take up to a minute. You&apos;ll check every row before anything is saved.</p>}
        {errorBox}
        <button type="submit" disabled={!file || busy !== null} className={`${buttonClass.primary} w-full py-3`}>
          {busy === "reading" ? "Reading your file…" : "Read file"}
        </button>
      </form>
    );
  }

  const set = (i: number, key: keyof ProductDraft, value: string) => setRows(rows.map((r, j) => (j === i ? { ...r, [key]: value } : r)));

  return (
    <div className="space-y-5">
      {!AI_READ.test(file?.name ?? "") && (
        <fieldset>
          <legend className="text-sm font-semibold text-ink">Match your columns</legend>
          <div className="mt-2 grid gap-3 sm:grid-cols-5">
            {FIELDS.map((f) => (
              <label key={f.key} className="block text-xs font-medium text-slate">
                {f.label}
                <select value={columns[f.key]} onChange={(e) => remap(f.key, e.target.value)} className={inputClass}>
                  <option value="">(none)</option>
                  {parsed.headers.map((h) => (
                    <option key={h} value={h}>
                      {h}
                    </option>
                  ))}
                </select>
              </label>
            ))}
          </div>
        </fieldset>
      )}

      <p className="text-sm text-slate">
        Found {rows.length} product{rows.length === 1 ? "" : "s"}. Fix or remove the rows marked in coral; only complete rows are imported.
      </p>
      <div className="overflow-x-auto rounded-xl border border-line">
        <table className="w-full min-w-[44rem] text-left text-sm">
          <thead className="bg-mist text-xs text-slate">
            <tr>
              <th className="px-3 py-2 font-medium">Name</th>
              <th className="px-3 py-2 font-medium">Price (₦)</th>
              <th className="px-3 py-2 font-medium">Stock</th>
              <th className="px-3 py-2 font-medium">Category</th>
              <th className="px-3 py-2 font-medium">Description</th>
              <th className="px-3 py-2">
                <span className="sr-only">Remove</span>
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {rows.map((r, i) => (
              <tr key={i} className={problems[i].length ? "bg-coral-tint/50" : ""}>
                {(["name", "price", "quantity", "category", "description"] as const).map((k) => (
                  <td key={k} className="px-2 py-1.5">
                    <input
                      value={r[k]}
                      onChange={(e) => set(i, k, e.target.value)}
                      aria-label={`${k} for row ${i + 1}`}
                      className="w-full rounded border-line px-2 py-1 text-sm focus:border-coral focus:ring-coral"
                    />
                  </td>
                ))}
                <td className="px-2 py-1.5 text-right">
                  <button type="button" onClick={() => setRows(rows.filter((_, j) => j !== i))} className="rounded p-1 text-slate hover:text-error" aria-label={`Remove row ${i + 1}`}>
                    <Trash2 className="h-4 w-4" />
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {problems.some((p) => p.length) && (
        <ul className="space-y-1 text-xs text-coral-hover">
          {problems.map((p, i) => (p.length ? <li key={i}>Row {i + 1}: {p.join(", ")}</li> : null))}
        </ul>
      )}
      <label className="flex items-center gap-3 text-sm text-ink">
        <input type="checkbox" checked={active} onChange={(e) => setActive(e.target.checked)} className="rounded border-line text-coral focus:ring-coral" />
        Agent can sell these straight away
      </label>
      {errorBox}
      <div className="flex flex-wrap justify-end gap-3">
        <button
          type="button"
          onClick={() => {
            setParsed(null);
            setColumns(null);
            setRows([]);
          }}
          className={buttonClass.secondary}
        >
          Choose another file
        </button>
        <button type="button" onClick={importRows} disabled={ready.length === 0 || busy !== null} className={buttonClass.primary}>
          {busy === "importing" ? "Importing…" : `Import ${ready.length} product${ready.length === 1 ? "" : "s"}`}
        </button>
      </div>
    </div>
  );
}
