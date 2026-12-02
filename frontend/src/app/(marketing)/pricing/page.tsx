import type { Metadata } from "next";
import Faq from "@/components/marketing/Faq";
import PlanCards from "@/components/marketing/PlanCards";
import { CtaBand, Display, Eyebrow, Lead, Section } from "@/components/marketing/ui";
import { pricingFaqs } from "@/lib/marketing";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Free, Pro (₦10,000) and Premium (₦50,000) plans per business. Every plan includes every feature.",
};

export default function PricingPage() {
  return (
    <>
      <Section tone="warm">
        <div className="mx-auto max-w-2xl text-center">
          <Eyebrow>Pricing</Eyebrow>
          <Display as="h1" className="mt-4 text-ink">
            Simple plans, priced in naira
          </Display>
          <Lead className="mt-6">Every plan includes every feature. Pick the one that fits how many customers message you.</Lead>
        </div>
        <div className="mt-14">
          <PlanCards />
        </div>
        <p className="mt-6 text-center text-sm text-slate">Prices are per business, per month. Forr takes no cut of your sales; Paystack&apos;s standard fee applies to each customer payment.</p>
      </Section>
      <Section>
        <div className="grid gap-10 lg:grid-cols-3">
          <div>
            <Eyebrow>Billing questions</Eyebrow>
            <Display className="mt-3 text-ink">Before you choose</Display>
          </div>
          <div className="lg:col-span-2">
            <Faq items={pricingFaqs} />
          </div>
        </div>
      </Section>
      <CtaBand />
    </>
  );
}
