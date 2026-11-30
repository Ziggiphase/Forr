import type { Metadata } from "next";
import LegalPage from "@/components/marketing/LegalPage";

export const metadata: Metadata = { title: "Terms of service" };

export default function TermsPage() {
  return (
    <LegalPage
      title="Terms of service"
      updated="30 November 2026"
      sections={[
        {
          heading: "Who these terms are between",
          body: ["These terms are between you, the business owner using Forr, and Forr. By creating an account you agree to them."],
        },
        {
          heading: "Your account",
          body: [
            "You must give accurate details and keep your password private. You are responsible for activity on your account and for the businesses you add.",
          ],
        },
        {
          heading: "Your content and your customers",
          body: [
            "You own the products, business information and conversations in your account. You let Forr use them only to run the service for you, including sending them to our AI provider to generate replies.",
            "You are responsible for having the right to message your customers on WhatsApp and Telegram, and for following those platforms' rules.",
          ],
        },
        {
          heading: "The AI agent",
          body: [
            "The agent answers from the information you provide. It can still make mistakes, so check your products and policies are accurate and review conversations in your Inbox.",
          ],
        },
        {
          heading: "Plans and payment",
          body: [
            "Paid plans are billed monthly per business through Paystack. Customer payments made through checkout links are processed by Paystack and settle to the bank account you provide.",
          ],
        },
        {
          heading: "Acceptable use",
          body: ["Do not use Forr for spam, fraud, illegal goods, or to mislead customers."],
        },
        {
          heading: "Ending your account",
          body: ["You can stop using Forr at any time. We may suspend accounts that break these terms."],
        },
        {
          heading: "Contact",
          body: ["Questions about these terms? Use the contact page."],
        },
      ]}
    />
  );
}
