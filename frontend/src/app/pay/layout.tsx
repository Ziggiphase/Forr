import type { Metadata } from "next";

// Customer checkout pages: no site navigation and kept out of search engines.
export const metadata: Metadata = { title: "Checkout", robots: { index: false, follow: false } };

export default function PayLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-warm">
      <header className="border-b border-line bg-white px-4 py-3 text-center text-xs text-slate">
        Secure checkout · Payments by Paystack
      </header>
      <main>{children}</main>
    </div>
  );
}
