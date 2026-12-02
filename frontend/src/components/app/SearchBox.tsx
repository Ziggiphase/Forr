"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { naira } from "@/lib/format";

// App top-bar search (Site Blueprint, section 5: App frame). Hidden on phones.
type Results = {
  businesses: { id: string; name: string; type?: string }[];
  products: { id: string; name: string; business_id: string; business_name: string }[];
  conversations: { id: string; business_id: string; business_name: string; customer_name?: string; customer_identifier: string }[];
  orders: { id: string; order_reference: string; business_id: string; business_name: string; amount_kobo: number }[];
};
const empty: Results = { businesses: [], products: [], conversations: [], orders: [] };

export default function SearchBox() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Results>(empty);
  const [searching, setSearching] = useState(false);
  const [open, setOpen] = useState(false);

  const active = query.length >= 2;

  useEffect(() => {
    if (query.length < 2) return;
    const t = setTimeout(async () => {
      setSearching(true);
      try {
        setResults({ ...empty, ...(await api<Partial<Results>>(`/search?q=${encodeURIComponent(query)}`)) });
        setOpen(true);
      } catch {
        // A failed search just shows no results; the next keystroke tries again.
      } finally {
        setSearching(false);
      }
    }, 300);
    return () => clearTimeout(t);
  }, [query]);

  const none = !results.businesses.length && !results.products.length && !results.conversations.length && !results.orders.length;
  const item = "block truncate rounded-lg px-3 py-1.5 text-sm text-ink hover:bg-warm";
  const heading = "px-3 pt-2 text-xs font-semibold uppercase tracking-wide text-slate";

  return (
    <div className="relative max-w-sm">
      <input
        type="search"
        placeholder="Search businesses, products, chats, orders"
        aria-label="Search"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onFocus={() => active && setOpen(true)}
        onBlur={() => setTimeout(() => setOpen(false), 200)}
        className="w-full rounded-lg border-line py-1.5 text-sm placeholder:text-slate focus:border-coral focus:ring-coral"
      />
      {open && active && (
        <div className="absolute left-0 right-0 top-full z-50 mt-2 max-h-96 overflow-y-auto rounded-xl border border-line bg-white p-2 shadow-lg">
          {searching ? (
            <p className="px-3 py-2 text-sm text-slate">Searching…</p>
          ) : none ? (
            <p className="px-3 py-2 text-sm text-slate">No results.</p>
          ) : (
            <>
              {results.orders.length > 0 && <p className={heading}>Orders</p>}
              {results.orders.map((o) => (
                <Link key={o.id} href={`/dashboard/businesses/${o.business_id}/orders?reference=${encodeURIComponent(o.order_reference)}`} className={item}>
                  <span className="font-mono">{o.order_reference}</span> · {naira(o.amount_kobo)} <span className="text-slate">in {o.business_name}</span>
                </Link>
              ))}
              {results.businesses.length > 0 && <p className={heading}>Businesses</p>}
              {results.businesses.map((b) => (
                <Link key={b.id} href={`/dashboard/businesses/${b.id}`} className={item}>{b.name}</Link>
              ))}
              {results.products.length > 0 && <p className={heading}>Products</p>}
              {results.products.map((p) => (
                <Link key={p.id} href={`/dashboard/businesses/${p.business_id}/products`} className={item}>
                  {p.name} <span className="text-slate">in {p.business_name}</span>
                </Link>
              ))}
              {results.conversations.length > 0 && <p className={heading}>Conversations</p>}
              {results.conversations.map((c) => (
                <Link key={c.id} href={`/dashboard/businesses/${c.business_id}/inbox?conversation=${c.id}`} className={item}>
                  {c.customer_name || c.customer_identifier} <span className="text-slate">in {c.business_name}</span>
                </Link>
              ))}
            </>
          )}
        </div>
      )}
    </div>
  );
}
