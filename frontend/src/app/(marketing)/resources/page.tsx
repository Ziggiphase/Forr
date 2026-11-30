import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, LifeBuoy, Newspaper } from "lucide-react";
import { Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { helpArticles } from "@/lib/help";

export const metadata: Metadata = { title: "Resources", description: "Guides and help for using Forr." };

export default function ResourcesPage() {
  return (
    <Section tone="warm" className="min-h-[60vh]">
      <Eyebrow>Resources</Eyebrow>
      <Display as="h1" className="mt-4 text-ink">
        Learn Forr
      </Display>
      <Lead className="mt-4 max-w-2xl">Everything you need to set up your agent and get the most from it.</Lead>
      <div className="mt-12 grid gap-6 md:grid-cols-2">
        <Link href="/resources/help" className="group rounded-2xl border border-line bg-white p-6 hover:border-ink">
          <LifeBuoy className="h-6 w-6 text-coral" aria-hidden />
          <h2 className="mt-4 text-xl font-semibold text-ink">Help centre</h2>
          <p className="mt-2 text-slate">{helpArticles.length} step-by-step guides on channels, the AI agent and billing.</p>
          <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-coral">
            Browse guides <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
          </span>
        </Link>
        <div className="rounded-2xl border border-dashed border-line p-6">
          <Newspaper className="h-6 w-6 text-slate" aria-hidden />
          <h2 className="mt-4 text-xl font-semibold text-ink">Blog</h2>
          <p className="mt-2 text-slate">Coming later: tips for selling in chat.</p>
        </div>
      </div>
    </Section>
  );
}
