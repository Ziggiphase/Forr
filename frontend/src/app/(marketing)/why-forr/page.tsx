import type { Metadata } from "next";
import { Banknote, ShieldCheck, Sparkles } from "lucide-react";
import { CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { comparison } from "@/lib/marketing";

export const metadata: Metadata = {
  title: "Why Forr",
  description: "Why small businesses use Forr instead of answering every chat by hand or hiring more staff.",
};

const reasons = [
  { icon: Sparkles, title: "An AI that sells, not just chats", text: "It answers from your catalogue and sends a payment link for the exact order, so questions turn into sales." },
  { icon: Banknote, title: "Built for naira payments", text: "Paystack checkout links and plans priced in naira. Customer payments settle to your bank." },
  { icon: ShieldCheck, title: "Honest by design", text: "No made-up prices or policies. If the agent doesn't know, it hands the chat to you." },
];

export default function WhyForrPage() {
  return (
    <>
      <Section tone="warm">
        <Eyebrow>Why Forr</Eyebrow>
        <Display as="h1" className="mt-4 max-w-3xl text-ink">
          Customers expect an answer now. Forr gives them one.
        </Display>
        <Lead className="mt-6 max-w-2xl">
          When a customer messages and waits, they often buy somewhere else. Answering every chat yourself takes your whole day, and
          hiring for it is expensive. Forr answers for you, accurately, and leaves the hard questions to you.
        </Lead>
      </Section>

      <Section>
        <div className="grid gap-6 md:grid-cols-3">
          {reasons.map((r) => (
            <div key={r.title} className="rounded-2xl border border-line p-6">
              <r.icon className="h-6 w-6 text-coral" aria-hidden />
              <h2 className="mt-4 text-lg font-semibold text-ink">{r.title}</h2>
              <p className="mt-2 text-slate">{r.text}</p>
            </div>
          ))}
        </div>
      </Section>

      <Section tone="sky">
        <Eyebrow>Compared</Eyebrow>
        <Display className="mt-3 text-ink">Forr, more staff, or doing it yourself</Display>
        <div className="mt-10 overflow-x-auto rounded-2xl border border-line bg-white">
          <table className="w-full min-w-[40rem] text-left text-sm">
            <thead className="bg-mist text-ink">
              <tr>
                <th scope="col" className="px-5 py-4 font-semibold">What you need</th>
                <th scope="col" className="px-5 py-4 font-semibold text-coral">Forr</th>
                <th scope="col" className="px-5 py-4 font-semibold">Hiring staff</th>
                <th scope="col" className="px-5 py-4 font-semibold">Answering yourself</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line text-slate">
              {comparison.map((row) => (
                <tr key={row.need}>
                  <th scope="row" className="px-5 py-4 font-medium text-ink">{row.need}</th>
                  <td className="px-5 py-4 font-medium text-ink">{row.forr}</td>
                  <td className="px-5 py-4">{row.staff}</td>
                  <td className="px-5 py-4">{row.manual}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Section>

      <CtaBand />
    </>
  );
}
