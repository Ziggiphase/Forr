import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { industryContent } from "@/lib/marketing";
import { industries } from "@/lib/site";

export const metadata: Metadata = {
  title: "Industries",
  description: "How fashion, food, beauty and electronics businesses use Forr to answer customers and sell in chat.",
};

export default function IndustriesPage() {
  return (
    <>
      <Section tone="warm">
        <Eyebrow>Industries</Eyebrow>
        <Display as="h1" className="mt-4 max-w-3xl text-ink">
          Made for businesses that sell in chat
        </Display>
        <Lead className="mt-6 max-w-2xl">See how shops like yours use Forr to answer faster and sell more.</Lead>
      </Section>
      <Section>
        <div className="grid gap-6 sm:grid-cols-2">
          {industries.map((i) => (
            <Link
              key={i.slug}
              href={`/industries/${i.slug}`}
              className="group rounded-2xl border border-line p-6 transition-colors hover:border-ink"
            >
              <h2 className="text-xl font-semibold text-ink">{i.label}</h2>
              <p className="mt-2 text-slate">{industryContent[i.slug].intro}</p>
              <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-coral">
                See how <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
              </span>
            </Link>
          ))}
        </div>
      </Section>
      <CtaBand />
    </>
  );
}
