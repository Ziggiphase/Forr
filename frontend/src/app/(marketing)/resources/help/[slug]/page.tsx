import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { Container } from "@/components/marketing/ui";
import { findArticle, helpArticles } from "@/lib/help";

type Props = { params: Promise<{ slug: string }> };

export const dynamicParams = false;

export function generateStaticParams() {
  return helpArticles.map((a) => ({ slug: a.slug }));
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const article = findArticle((await params).slug);
  if (!article) return { title: "Not found" };
  return { title: article.title, description: article.summary };
}

export default async function HelpArticlePage({ params }: Props) {
  const article = findArticle((await params).slug);
  if (!article) notFound();
  const related = helpArticles.filter((a) => a.topic === article.topic && a.slug !== article.slug);

  return (
    <Container className="py-12 sm:py-16">
      <Link href="/resources/help" className="inline-flex items-center gap-1 text-sm font-medium text-slate hover:text-ink">
        <ArrowLeft className="h-4 w-4" aria-hidden /> Help centre
      </Link>
      <div className="mt-8 grid gap-12 lg:grid-cols-3">
        <article className="lg:col-span-2">
          <p className="text-sm font-semibold uppercase tracking-wide text-coral">{article.topic}</p>
          <h1 className="mt-3 text-3xl font-semibold tracking-tight text-ink sm:text-4xl">{article.title}</h1>
          <p className="mt-5 text-lg leading-relaxed text-slate">{article.intro}</p>
          {article.steps && (
            <ol className="mt-8 space-y-4">
              {article.steps.map((step, i) => (
                <li key={step} className="flex gap-4">
                  <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-ink text-xs font-semibold text-white">{i + 1}</span>
                  <span className="pt-0.5 leading-relaxed text-ink">{step}</span>
                </li>
              ))}
            </ol>
          )}
          {article.notes && (
            <div className="mt-8 space-y-3 rounded-xl bg-sky-tint/60 p-5">
              {article.notes.map((n) => (
                <p key={n} className="leading-relaxed text-ink">{n}</p>
              ))}
            </div>
          )}
          <p className="mt-10 text-sm text-slate">
            Still stuck? <Link href="/contact" className="font-medium text-coral underline">Contact us</Link>.
          </p>
        </article>
        {related.length > 0 && (
          <aside>
            <h2 className="text-sm font-semibold uppercase tracking-wide text-slate">Related</h2>
            <ul className="mt-4 space-y-3">
              {related.map((a) => (
                <li key={a.slug}>
                  <Link href={`/resources/help/${a.slug}`} className="block rounded-xl border border-line p-4 hover:border-ink">
                    <span className="block font-semibold text-ink">{a.title}</span>
                    <span className="mt-1 block text-sm text-slate">{a.summary}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </aside>
        )}
      </div>
    </Container>
  );
}
