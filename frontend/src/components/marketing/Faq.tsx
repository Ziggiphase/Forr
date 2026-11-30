import { ChevronDown } from "lucide-react";

export type FaqItem = { q: string; a: string };

export default function Faq({ items }: { items: FaqItem[] }) {
  return (
    <div className="divide-y divide-line border-y border-line">
      {items.map((item) => (
        <details key={item.q} className="group py-5">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-4 text-left text-lg font-medium text-ink">
            {item.q}
            <ChevronDown className="h-5 w-5 shrink-0 text-slate transition-transform group-open:rotate-180" aria-hidden />
          </summary>
          <p className="mt-3 max-w-3xl leading-relaxed text-slate">{item.a}</p>
        </details>
      ))}
    </div>
  );
}
