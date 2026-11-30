import type { Metadata } from "next";
import { cookies } from "next/headers";
import Link from "next/link";
import { notFound } from "next/navigation";

// Admin only (Site Blueprint, section 8): anyone else gets a 404, so the area doesn't reveal itself.
// Checked on the server with the backend before any admin page renders.
// The tab title says "Admin" only to admins; everyone else sees the same title as any 404.
export async function generateMetadata(): Promise<Metadata> {
  return { title: (await isAdmin()) ? "Admin" : "Page not found", robots: { index: false, follow: false } };
}

const BACKEND_URL = process.env.BACKEND_URL ?? "http://localhost:8000";

async function isAdmin(): Promise<boolean> {
  const cookieHeader = (await cookies()).toString();
  if (!cookieHeader) return false;
  try {
    const res = await fetch(`${BACKEND_URL}/api/v1/users/me`, { headers: { cookie: cookieHeader }, cache: "no-store" });
    return res.ok && (await res.json()).role === "admin";
  } catch {
    return false;
  }
}

const links = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/users", label: "Users" },
  { href: "/admin/businesses", label: "Businesses" },
  { href: "/admin/payments", label: "Payments" },
];

export default async function AdminLayout({ children }: { children: React.ReactNode }) {
  if (!(await isAdmin())) notFound();
  return (
    <div className="min-h-screen bg-mist">
      <header className="bg-ink text-white">
        <div className="mx-auto flex h-14 max-w-6xl items-center gap-6 overflow-x-auto px-4 sm:px-6">
          <span className="shrink-0 font-semibold">Forr admin</span>
          <nav className="flex gap-4 text-sm" aria-label="Admin">
            {links.map((l) => (
              <Link key={l.href} href={l.href} className="shrink-0 text-white/80 hover:text-white">
                {l.label}
              </Link>
            ))}
          </nav>
        </div>
      </header>
      <main>{children}</main>
    </div>
  );
}
