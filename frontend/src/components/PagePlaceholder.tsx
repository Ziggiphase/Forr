import Link from "next/link";

type Props = {
  title: string;
  route: string;
  purpose: string;
  /** Which build step fills this page in (Site Blueprint, section 10). */
  step: string;
  links?: { href: string; label: string }[];
};

// Skeleton page: a titled empty page that shows where it sits in the blueprint.
export default function PagePlaceholder({ title, route, purpose, step, links = [] }: Props) {
  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-12 sm:px-6">
      <p className="font-mono text-xs text-slate">{route}</p>
      <h1 className="mt-2 text-3xl font-semibold tracking-tight text-ink">{title}</h1>
      <p className="mt-3 text-base text-slate">{purpose}</p>
      <div className="mt-6 rounded-xl border border-dashed border-line bg-mist px-4 py-3 text-sm text-slate">
        Skeleton page. Content arrives in the build step: <span className="font-medium text-ink">{step}</span>.
      </div>
      {links.length > 0 && (
        <ul className="mt-6 flex flex-wrap gap-3">
          {links.map((l) => (
            <li key={l.href + l.label}>
              <Link
                href={l.href}
                className="inline-flex items-center rounded-lg border border-line px-3 py-2 text-sm font-medium text-ink hover:border-coral hover:text-coral"
              >
                {l.label}
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
