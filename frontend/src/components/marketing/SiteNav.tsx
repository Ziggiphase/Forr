"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ChevronDown, Menu, X } from "lucide-react";
import { industries, productPages } from "@/lib/site";

type MenuKey = "product" | "industries" | "resources";

const menus: { key: MenuKey; label: string; items: { href: string; label: string; blurb?: string }[] }[] = [
  {
    key: "product",
    label: "Product",
    items: productPages.map((p) => ({ href: `/product/${p.slug}`, label: p.label, blurb: p.blurb })),
  },
  {
    key: "industries",
    label: "Industries",
    items: [
      ...industries.map((i) => ({ href: `/industries/${i.slug}`, label: i.label })),
      { href: "/industries", label: "All industries" },
    ],
  },
  {
    key: "resources",
    label: "Resources",
    items: [{ href: "/resources/help", label: "Help centre", blurb: "Guides for setting up and using Forr" }],
  },
];

const plainLinks = [
  { href: "/pricing", label: "Pricing" },
  { href: "/why-forr", label: "Why Forr" },
];

export default function SiteNav() {
  const pathname = usePathname();
  const [open, setOpen] = useState<MenuKey | null>(null);
  const [mobile, setMobile] = useState(false);
  const navRef = useRef<HTMLElement>(null);

  // Close menus on navigation (reset during render, React's recommended pattern) and on outside click.
  const [lastPath, setLastPath] = useState(pathname);
  if (pathname !== lastPath) {
    setLastPath(pathname);
    setOpen(null);
    setMobile(false);
  }
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      if (navRef.current && !navRef.current.contains(e.target as Node)) setOpen(null);
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);

  return (
    <header className="sticky top-0 z-40 border-b border-line bg-white/95 backdrop-blur">
      <nav ref={navRef} className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4 sm:px-6" aria-label="Main">
        <Link href="/" className="text-xl font-semibold tracking-tight text-ink">
          Forr
        </Link>

        <ul className="hidden items-center gap-1 lg:flex">
          {menus.map((m) => (
            <li key={m.key} className="relative">
              <button
                type="button"
                aria-expanded={open === m.key}
                onClick={() => setOpen(open === m.key ? null : m.key)}
                className="inline-flex items-center gap-1 rounded-lg px-3 py-2 text-sm font-medium text-ink hover:bg-mist"
              >
                {m.label}
                <ChevronDown className="h-4 w-4" aria-hidden />
              </button>
              {open === m.key && (
                <div className="absolute left-0 top-full mt-2 w-72 rounded-xl border border-line bg-white p-2 shadow-lg">
                  {m.items.map((item) => (
                    <Link key={item.href} href={item.href} className="block rounded-lg px-3 py-2 hover:bg-warm">
                      <span className="block text-sm font-medium text-ink">{item.label}</span>
                      {item.blurb && <span className="block text-xs text-slate">{item.blurb}</span>}
                    </Link>
                  ))}
                </div>
              )}
            </li>
          ))}
          {plainLinks.map((l) => (
            <li key={l.href}>
              <Link href={l.href} className="rounded-lg px-3 py-2 text-sm font-medium text-ink hover:bg-mist">
                {l.label}
              </Link>
            </li>
          ))}
        </ul>

        <div className="ml-auto hidden items-center gap-2 lg:flex">
          <Link href="/login" className="rounded-lg px-3 py-2 text-sm font-medium text-ink hover:bg-mist">
            Log in
          </Link>
          <Link
            href="/signup"
            className="rounded-lg bg-coral px-4 py-2 text-sm font-semibold text-white hover:bg-coral-hover"
          >
            Start free trial
          </Link>
        </div>

        <button
          type="button"
          className="ml-auto rounded-lg p-2 text-ink hover:bg-mist lg:hidden"
          aria-label={mobile ? "Close menu" : "Open menu"}
          aria-expanded={mobile}
          onClick={() => setMobile(!mobile)}
        >
          {mobile ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </nav>

      {mobile && (
        <div className="border-t border-line bg-white px-4 pb-6 pt-2 lg:hidden">
          {menus.map((m) => (
            <div key={m.key} className="border-b border-line py-3">
              <p className="text-xs font-semibold uppercase tracking-wide text-slate">{m.label}</p>
              {m.items.map((item) => (
                <Link key={item.href} href={item.href} className="block py-2 text-sm font-medium text-ink">
                  {item.label}
                </Link>
              ))}
            </div>
          ))}
          {plainLinks.map((l) => (
            <Link key={l.href} href={l.href} className="block border-b border-line py-3 text-sm font-medium text-ink">
              {l.label}
            </Link>
          ))}
          <div className="mt-4 flex flex-col gap-2">
            <Link href="/login" className="rounded-lg border border-line px-4 py-2 text-center text-sm font-medium text-ink">
              Log in
            </Link>
            <Link href="/signup" className="rounded-lg bg-coral px-4 py-2 text-center text-sm font-semibold text-white">
              Start free trial
            </Link>
          </div>
        </div>
      )}
    </header>
  );
}
