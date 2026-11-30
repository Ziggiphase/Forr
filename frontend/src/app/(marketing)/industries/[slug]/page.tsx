import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ChatMock from "@/components/marketing/ChatMock";
import { ButtonLink, CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { industryContent } from "@/lib/marketing";
import { industries } from "@/lib/site";

type Props = { params: Promise<{ slug: string }> };

const find = (slug: string) => industries.find((i) => i.slug === slug);

export const dynamicParams = false;

export function generateStaticParams() {
  return industries.map((i) => ({ slug: i.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const industry = find((await params).slug);
  if (!industry) return { title: "Not found" };
  return { title: `Forr for ${industry.label.toLowerCase()}`, description: industryContent[industry.slug].intro };
}

export default async function IndustryPage({ params }: Props) {
  const industry = find((await params).slug);
  if (!industry) notFound();
  const content = industryContent[industry.slug];

  return (
    <>
      <section className="bg-warm">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-2">
          <div>
            <Eyebrow>{industry.label}</Eyebrow>
            <Display as="h1" className="mt-4 text-ink">
              {content.intro}
            </Display>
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
        <div className="grid gap-12 lg:grid-cols-3">
          <div>
            <Eyebrow>The problem</Eyebrow>
            <Lead className="mt-4 text-ink">{content.problem}</Lead>
          </div>
          <div className="grid gap-6 sm:grid-cols-3 lg:col-span-2">
            {content.uses.map((u) => (
              <div key={u.title} className="rounded-2xl border border-line p-6">
                <h2 className="text-lg font-semibold text-ink">{u.title}</h2>
                <p className="mt-2 text-slate">{u.text}</p>
              </div>
            ))}
          </div>
        </div>
        <p className="mt-10 text-sm text-slate">The chat shown is an example of how the agent replies.</p>
      </Section>

      <CtaBand title={`Try Forr for your ${industry.label.toLowerCase()} business`} />
    </>
  );
}
