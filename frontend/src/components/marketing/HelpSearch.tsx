"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { Search } from "lucide-react";
import type { HelpArticle } from "@/lib/help";

type Props = { articles: HelpArticle[]; topics: readonly string[] };

export default function HelpSearch({ articles, topics }: Props) {
  const [query, setQuery] = useState("");
  const q = query.trim().toLowerCase();
  const matches = useMemo(
    () => (q ? articles.filter((a) => `${a.title} ${a.summary} ${a.intro}`.toLowerCase().includes(q)) : articles),
    [articles, q],
  );

  return (
    <div>
      <label className="relative block max-w-xl">
        <span className="sr-only">Search help articles</span>
        <Search className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-slate" aria-hidden />
        <input
          type="search"
          aria-label="Search help articles"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search, e.g. Telegram, refund, upgrade"
          className="w-full rounded-xl border-line py-3 pl-12 pr-4 text-base placeholder:text-slate focus:border-coral focus:ring-coral"
        />
      </label>

      {matches.length === 0 ? (
        <p className="mt-10 rounded-xl border border-dashed border-line bg-mist p-6 text-slate" role="status">
          No results for &ldquo;{query}&rdquo;. Try another word, or <Link href="/contact" className="font-medium text-coral underline">contact us</Link>.
        </p>
      ) : (
        <div className="mt-12 grid gap-10 md:grid-cols-2">
          {topics
            .map((topic) => ({ topic, items: matches.filter((a) => a.topic === topic) }))
            .filter((g) => g.items.length > 0)
            .map((g) => (
              <section key={g.topic}>
                <h2 className="text-sm font-semibold uppercase tracking-wide text-coral">{g.topic}</h2>
                <ul className="mt-4 space-y-3">
                  {g.items.map((a) => (
                    <li key={a.slug}>
                      <Link href={`/resources/help/${a.slug}`} className="block rounded-xl border border-line p-4 hover:border-ink">
                        <span className="block font-semibold text-ink">{a.title}</span>
                        <span className="mt-1 block text-sm text-slate">{a.summary}</span>
                      </Link>
                    </li>
                  ))}
                </ul>
              </section>
            ))}
        </div>
      )}
    </div>
  );
}
