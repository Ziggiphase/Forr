// Products: shared shape, categories and the column guessing used by file upload.

export type Product = {
  id: string;
  name: string;
  price_kobo: number; // whole kobo; show with naira() from lib/format
  description: string | null;
  quantity: number;
  category: string;
  status: "active" | "draft" | string;
  photo_id: string | null; // the photo the agent sends when a customer asks to see it
};

/** A product photo's public address (WhatsApp fetches the same one). */
export const photoUrl = (photoId: string) => `/api/v1/media/${photoId}`;

export type ProductDraft = { name: string; price: string; quantity: string; category: string; description: string };

export const CATEGORIES = ["Electronics", "Clothing & Apparel", "Food & Groceries", "Health & Beauty", "Home & Furniture", "Services", "Other"];

export const FIELDS = [
  { key: "name", label: "Name", match: /^(product|item|name|title)/i },
  { key: "price", label: "Price (₦)", match: /(price|amount|cost|naira|₦)/i },
  { key: "quantity", label: "Stock", match: /(qty|quantity|stock|units|available)/i },
  { key: "category", label: "Category", match: /(category|type|group|section)/i },
  { key: "description", label: "Description", match: /(desc|detail|about|note)/i },
] as const;

export type FieldKey = (typeof FIELDS)[number]["key"];

/** Pick the file column that most likely holds each field; "" when none fits. */
export function guessColumns(headers: string[]): Record<FieldKey, string> {
  const used = new Set<string>();
  const result = {} as Record<FieldKey, string>;
  for (const field of FIELDS) {
    const exact = headers.find((h) => h.trim().toLowerCase() === field.key && !used.has(h));
    const pick = exact ?? headers.find((h) => field.match.test(h) && !used.has(h)) ?? "";
    if (pick) used.add(pick);
    result[field.key] = pick;
  }
  return result;
}

/** "₦8,500.00" or "8500" -> 8500; NaN when there is no number. */
export function parsePrice(value: unknown): number {
  if (typeof value === "number") return value;
  const cleaned = String(value ?? "").replace(/[^0-9.]/g, "");
  return cleaned ? Number(cleaned) : NaN;
}

/** Naira the owner typed -> whole kobo for the API (prices are stored in kobo). */
export const nairaToKobo = (amount: number) => Math.round(amount * 100);

/** Whole kobo -> the naira figure to show in an input box: 850000 -> "8500", 850050 -> "8500.5". */
export const koboToNairaInput = (kobo: number) => String(kobo / 100);

export function draftProblems(d: ProductDraft): string[] {
  const problems: string[] = [];
  if (!d.name.trim()) problems.push("Missing name");
  const price = parsePrice(d.price);
  if (!Number.isFinite(price) || nairaToKobo(price) <= 0) problems.push("Missing or invalid price");
  const qty = Number(d.quantity || 0);
  if (!Number.isInteger(qty) || qty < 0) problems.push("Stock must be a whole number");
  return problems;
}

export function draftToPayload(d: ProductDraft, status: "active" | "draft") {
  return {
    name: d.name.trim(),
    price_kobo: nairaToKobo(parsePrice(d.price)),
    quantity: Number(d.quantity || 0),
    category: d.category.trim() || "Other",
    description: d.description.trim() || null,
    status,
  };
}
