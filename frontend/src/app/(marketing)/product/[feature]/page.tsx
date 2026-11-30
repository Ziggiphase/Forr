import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowRight } from "lucide-react";
import ChatMock from "@/components/marketing/ChatMock";
import { ButtonLink, CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { features } from "@/lib/marketing";
import { productPages } from "@/lib/site";

type Props = { params: Promise<{ feature: string }> };

const find = (slug: string) => productPages.find((p) => p.slug === slug);

export const dynamicParams = false;

export function generateStaticParams() {
  return productPages.map((p) => ({ feature: p.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const page = find((await params).feature);
  if (!page) return { title: "Not found" };
  return { title: page.label, description: features[page.slug].intro };
}

export default async function ProductPage({ params }: Props) {
  const page = find((await params).feature);
  if (!page) notFound();
  const content = features[page.slug];

  return (
    <>
      <section className="bg-warm">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-2">
          <div>
            <Eyebrow>{content.eyebrow}</Eyebrow>
            <Display as="h1" className="mt-4 text-ink">
              {content.headline}
            </Display>
            <Lead className="mt-6">{content.intro}</Lead>
            <ButtonLink href="/signup" className="mt-8">
              Start free trial
            </ButtonLink>
          </div>
          <div className="flex justify-center lg:justify-end">
            <ChatMock {...content.chat} />
          </div>
        </div>
      </section>

      <Section>
        <div className="grid gap-6 sm:grid-cols-2">
          {content.benefits.map((b) => (
            <div key={b.title} className="rounded-2xl border border-line p-6">
              <h2 className="text-lg font-semibold text-ink">{b.title}</h2>
              <p className="mt-2 text-slate">{b.text}</p>
            </div>
          ))}
        </div>
      </Section>

      <Section tone="sky">
        <Eyebrow>How it works</Eyebrow>
        <Display className="mt-3 text-ink">Three steps</Display>
        <ol className="mt-10 grid gap-6 md:grid-cols-3">
          {content.steps.map((step, i) => (
            <li key={step} className="rounded-2xl bg-white p-6">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ink text-sm font-semibold text-white">{i + 1}</span>
              <p className="mt-4 font-medium text-ink">{step}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section>
        <h2 className="text-xl font-semibold text-ink">More of Forr</h2>
        <div className="mt-6 grid gap-4 sm:grid-cols-3">
          {productPages
            .filter((p) => p.slug !== page.slug)
            .map((p) => (
              <Link
                key={p.slug}
                href={`/product/${p.slug}`}
                className="group rounded-xl border border-line p-5 hover:border-ink"
              >
                <span className="flex items-center justify-between font-semibold text-ink">
                  {p.label}
                  <ArrowRight className="h-4 w-4 text-coral transition-transform group-hover:translate-x-1" aria-hidden />
                </span>
                <span className="mt-1 block text-sm text-slate">{p.blurb}</span>
              </Link>
            ))}
        </div>
      </Section>

      <CtaBand />
    </>
  );
}
