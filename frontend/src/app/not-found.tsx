import Link from "next/link";

export default function NotFound() {
  return (
    <main className="flex min-h-screen flex-col items-center justify-center px-4 text-center">
      <p className="text-sm font-semibold text-coral">404</p>
      <h1 className="mt-2 font-serif text-5xl text-ink">Page not found</h1>
      <p className="mt-3 text-slate">The page you are looking for does not exist or has moved.</p>
      <div className="mt-6 flex gap-3">
        <Link href="/" className="rounded-lg bg-coral px-4 py-2 text-sm font-semibold text-white hover:bg-coral-hover">
          Go home
        </Link>
        <Link href="/dashboard" className="rounded-lg border border-line px-4 py-2 text-sm font-medium text-ink">
          Dashboard
        </Link>
      </div>
    </main>
  );
}
