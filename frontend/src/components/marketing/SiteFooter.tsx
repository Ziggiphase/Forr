import Link from "next/link";
import { footerLinks } from "@/lib/site";

export default function SiteFooter() {
  return (
    <footer className="mt-auto bg-ink text-white">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-12 sm:grid-cols-2 sm:px-6 lg:grid-cols-5">
        <div>
          <Link href="/" className="text-xl font-semibold tracking-tight">
            Forr
          </Link>
          <p className="mt-2 text-sm text-white/70">AI sales agent for WhatsApp and Telegram.</p>
        </div>
        {footerLinks.map((col) => (
          <div key={col.title}>
            <p className="text-sm font-semibold">{col.title}</p>
            <ul className="mt-3 space-y-2">
              {col.links.map((l) => (
                <li key={l.href}>
                  <Link href={l.href} className="text-sm text-white/70 hover:text-white">
                    {l.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-white/10 px-4 py-4 text-center text-xs text-white/60">
        © {new Date().getFullYear()} Forr
      </div>
    </footer>
  );
}
