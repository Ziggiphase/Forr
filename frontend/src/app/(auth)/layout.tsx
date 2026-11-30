import Link from "next/link";
import ChatMock from "@/components/marketing/ChatMock";
import { features } from "@/lib/marketing";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="flex flex-col px-4 py-6 sm:px-10">
        <Link href="/" className="text-xl font-semibold tracking-tight text-ink">
          Forr
        </Link>
        <main className="flex flex-1 items-center justify-center py-12">{children}</main>
      </div>
      <aside className="hidden flex-col items-center justify-center gap-8 bg-warm p-12 lg:flex" aria-hidden>
        <ChatMock {...features["ai-agent"].chat} />
        <p className="max-w-sm text-center text-slate">Your AI agent answers customers on WhatsApp and Telegram, day and night.</p>
      </aside>
    </div>
  );
}
