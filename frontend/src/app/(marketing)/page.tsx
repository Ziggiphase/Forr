import type { Metadata } from "next";
import Link from "next/link";
import { ArrowRight, MessageCircle, Send } from "lucide-react";
import ChatMock from "@/components/marketing/ChatMock";
import Faq from "@/components/marketing/Faq";
import { ButtonLink, CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { features, homeFaqs } from "@/lib/marketing";
import { industries, plans, productPages } from "@/lib/site";

export const metadata: Metadata = {
  title: { absolute: "Forr: an AI sales agent for WhatsApp and Telegram" },
  description: "Forr answers your customers on WhatsApp and Telegram from your own catalogue, and sends Paystack payment links in the chat.",
};

const steps = [
  { title: "Add your products", text: "Upload a CSV, Excel, PDF or Word file, or add products by hand." },
  { title: "Connect your chat", text: "Link WhatsApp through Twilio, or your Telegram bot." },
  { title: "Turn the agent on", text: "It answers customers and sends payment links. You step in when needed." },
];

export default function HomePage() {
  return (
    <>
      {/* Hero */}
      <section className="overflow-hidden bg-warm">
        <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 py-16 sm:px-6 sm:py-24 lg:grid-cols-2">
          <div>
            <Eyebrow>AI sales agent for small businesses</Eyebrow>
            <Display as="h1" className="mt-4 text-ink">
              Answer every customer. Close every sale.
            </Display>
            <Lead className="mt-6 max-w-xl">
              Forr replies to your customers on WhatsApp and Telegram, day and night, using your own products and prices, and
              sends a Paystack payment link when they&apos;re ready to buy.
            </Lead>
            <div className="mt-8 flex flex-wrap gap-3">
              <ButtonLink href="/signup">Start free trial</ButtonLink>
              <ButtonLink href="/pricing" variant="secondary">
                See pricing
              </ButtonLink>
            </div>
            <p className="mt-4 text-sm text-slate">Free for your first 50 conversations a month. No card needed.</p>
          </div>
          <div className="flex justify-center lg:justify-end">
            <ChatMock {...features["catalogue-checkout"].chat} />
          </div>
        </div>
      </section>

      {/* Channels */}
      <div className="border-y border-line bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-center gap-x-10 gap-y-3 px-4 py-6 text-sm text-slate sm:px-6">
          <span>Works where your customers already are:</span>
          <span className="inline-flex items-center gap-2 font-semibold text-ink">
            <MessageCircle className="h-5 w-5 text-coral" aria-hidden /> WhatsApp
          </span>
          <span className="inline-flex items-center gap-2 font-semibold text-ink">
            <Send className="h-5 w-5 text-coral" aria-hidden /> Telegram
          </span>
          <span className="text-slate">Instagram and Facebook coming soon</span>
        </div>
      </div>

      {/* How it works */}
      <Section>
        <div className="max-w-2xl">
          <Eyebrow>How it works</Eyebrow>
          <Display className="mt-3 text-ink">Set up in three steps</Display>
        </div>
        <ol className="mt-12 grid gap-6 md:grid-cols-3">
          {steps.map((s, i) => (
            <li key={s.title} className="rounded-2xl border border-line p-6">
              <span className="flex h-9 w-9 items-center justify-center rounded-full bg-ink text-sm font-semibold text-white">{i + 1}</span>
              <h3 className="mt-4 text-lg font-semibold text-ink">{s.title}</h3>
              <p className="mt-2 text-slate">{s.text}</p>
            </li>
          ))}
        </ol>
      </Section>

      {/* Features */}
      <Section tone="sky">
        <div className="max-w-2xl">
          <Eyebrow>What you get</Eyebrow>
          <Display className="mt-3 text-ink">Everything a chat-first shop needs</Display>
        </div>
        <div className="mt-12 grid gap-6 sm:grid-cols-2">
          {productPages.map((p) => (
            <Link
              key={p.slug}
              href={`/product/${p.slug}`}
              className="group rounded-2xl border border-line bg-white p-6 transition-colors hover:border-ink"
            >
              <h3 className="text-xl font-semibold text-ink">{p.label}</h3>
              <p className="mt-2 text-slate">{features[p.slug].intro}</p>
              <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold text-coral">
                Learn more <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" aria-hidden />
              </span>
            </Link>
          ))}
        </div>
      </Section>

      {/* Example chat */}
      <Section>
        <div className="grid items-center gap-12 lg:grid-cols-2">
          <div>
            <Eyebrow>Honest answers</Eyebrow>
            <Display className="mt-3 text-ink">It knows when to hand over</Display>
            <Lead className="mt-6">
              The agent only answers from what you&apos;ve told it. Anything else goes to you, and the customer is told someone
              will reply shortly, so nobody is left waiting in silence.
            </Lead>
            <ButtonLink href="/product/ai-agent" variant="secondary" className="mt-8">
              How the AI agent works
            </ButtonLink>
          </div>
          <div className="flex justify-center">
            <ChatMock {...features.inbox.chat} />
          </div>
        </div>
      </Section>

      {/* Industries */}
      <Section tone="warm">
        <div className="max-w-2xl">
          <Eyebrow>Industries</Eyebrow>
          <Display className="mt-3 text-ink">Built for shops that sell in chat</Display>
        </div>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {industries.map((i) => (
            <Link
              key={i.slug}
              href={`/industries/${i.slug}`}
              className="flex items-center justify-between rounded-xl border border-line bg-white px-5 py-4 font-semibold text-ink hover:border-ink"
            >
              {i.label}
              <ArrowRight className="h-4 w-4 text-coral" aria-hidden />
            </Link>
          ))}
        </div>
      </Section>

      {/* Pricing teaser */}
      <Section>
        <div className="flex flex-col gap-8 rounded-3xl border border-line p-8 sm:p-12 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <Eyebrow>Pricing</Eyebrow>
            <Display className="mt-3 text-ink">Start free. Upgrade as you grow.</Display>
            <p className="mt-4 text-slate">
              {plans.map((p) => `${p.name} ${p.price}`).join(" · ")} a month, per business. Every plan has every feature.
            </p>
          </div>
          <ButtonLink href="/pricing" className="shrink-0">
            Compare plans
          </ButtonLink>
        </div>
      </Section>

      {/* FAQ */}
      <Section tone="warm">
        <div className="grid gap-10 lg:grid-cols-3">
          <div>
            <Eyebrow>Questions</Eyebrow>
            <Display className="mt-3 text-ink">Good to know</Display>
          </div>
          <div className="lg:col-span-2">
            <Faq items={homeFaqs} />
          </div>
        </div>
      </Section>

      <CtaBand />
    </>
  );
}
