import type { Metadata } from "next";
import HelpSearch from "@/components/marketing/HelpSearch";
import { Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { helpArticles } from "@/lib/help";
import { helpTopics } from "@/lib/site";

export const metadata: Metadata = {
  title: "Help centre",
  description: "Guides for setting up Forr: connecting WhatsApp and Telegram, teaching your AI agent, and billing.",
};

export default function HelpCentrePage() {
  return (
    <Section tone="warm" className="min-h-[60vh]">
      <Eyebrow>Help centre</Eyebrow>
      <Display as="h1" className="mt-4 text-ink">
        How can we help?
      </Display>
      <Lead className="mt-4 max-w-2xl">Step-by-step guides for setting up and running Forr.</Lead>
      <div className="mt-10">
        <HelpSearch articles={helpArticles} topics={helpTopics} />
      </div>
    </Section>
  );
}
