import { Container } from "./ui";

export type LegalSection = { heading: string; body: string[] };

/** Static legal text. Marked as a draft until a lawyer has reviewed it. */
export default function LegalPage({ title, updated, sections }: { title: string; updated: string; sections: LegalSection[] }) {
  return (
    <Container className="max-w-3xl py-12 sm:py-16">
      <h1 className="text-4xl font-semibold tracking-tight text-ink">{title}</h1>
      <p className="mt-2 text-sm text-slate">Last updated {updated}</p>
      <p className="mt-6 rounded-xl border border-coral/40 bg-coral-tint/60 px-4 py-3 text-sm text-ink">
        Draft for review. This text has not yet been checked by a lawyer and is not final.
      </p>
      <div className="mt-10 space-y-10">
        {sections.map((s, i) => (
          <section key={s.heading}>
            <h2 className="text-xl font-semibold text-ink">
              {i + 1}. {s.heading}
            </h2>
            {s.body.map((p) => (
              <p key={p} className="mt-3 leading-relaxed text-slate">
                {p}
              </p>
            ))}
          </section>
        ))}
      </div>
    </Container>
  );
}
