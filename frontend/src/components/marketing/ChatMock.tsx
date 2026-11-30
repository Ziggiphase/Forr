import { Bot, CreditCard } from "lucide-react";

export type ChatLine =
  | { from: "customer" | "agent"; text: string }
  | { from: "checkout"; text: string; amount: string };

/** An illustrative chat between a customer and the Forr agent. Example content only. */
export default function ChatMock({ business, lines, channel = "WhatsApp" }: { business: string; lines: ChatLine[]; channel?: string }) {
  return (
    <figure className="w-full max-w-md rounded-2xl border border-line bg-white shadow-xl shadow-ink/5">
      <figcaption className="flex items-center gap-3 border-b border-line px-4 py-3">
        <span className="flex h-9 w-9 items-center justify-center rounded-full bg-coral-tint text-coral-hover">
          <Bot className="h-5 w-5" aria-hidden />
        </span>
        <span>
          <span className="block text-sm font-semibold text-ink">{business}</span>
          <span className="block text-xs text-slate">AI agent · {channel}</span>
        </span>
      </figcaption>
      <ol className="space-y-3 bg-mist/60 px-4 py-5">
        {lines.map((line, i) =>
          line.from === "checkout" ? (
            <li key={i} className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm border border-line bg-white p-3">
              <span className="flex items-center gap-2 text-sm font-semibold text-ink">
                <CreditCard className="h-4 w-4 text-coral" aria-hidden /> Pay {line.amount}
              </span>
              <span className="mt-1 block text-xs text-slate">{line.text}</span>
            </li>
          ) : (
            <li
              key={i}
              className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm leading-relaxed ${
                line.from === "customer"
                  ? "rounded-bl-sm bg-white text-ink"
                  : "ml-auto rounded-br-sm bg-ink text-white"
              }`}
            >
              <span className="sr-only">{line.from === "customer" ? "Customer: " : "Agent: "}</span>
              {line.text}
            </li>
          ),
        )}
      </ol>
    </figure>
  );
}
