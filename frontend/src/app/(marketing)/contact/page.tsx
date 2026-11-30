import type { Metadata } from "next";
import Link from "next/link";
import ContactForm from "@/components/marketing/ContactForm";
import { Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";

export const metadata: Metadata = { title: "Contact", description: "Send the Forr team a message." };

export default function ContactPage() {
  return (
    <Section tone="warm">
      <div className="grid gap-12 lg:grid-cols-2">
        <div>
          <Eyebrow>Contact</Eyebrow>
          <Display as="h1" className="mt-4 text-ink">
            Talk to us
          </Display>
          <Lead className="mt-6">Questions about Forr, a plan, or your account? Send us a message and we&apos;ll reply by email.</Lead>
          <p className="mt-6 text-slate">
            Setting something up? The <Link href="/resources/help" className="font-medium text-coral underline">Help centre</Link>{" "}
            may have the answer already.
          </p>
        </div>
        <ContactForm />
      </div>
    </Section>
  );
}
