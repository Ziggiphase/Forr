import type { Metadata } from "next";
import LegalPage from "@/components/marketing/LegalPage";

export const metadata: Metadata = { title: "Privacy policy" };

// Lists only data Forr actually stores (see the Data sheet in the Site Blueprint).
export default function PrivacyPage() {
  return (
    <LegalPage
      title="Privacy policy"
      updated="30 November 2026"
      sections={[
        {
          heading: "What we collect from business owners",
          body: [
            "Your name, email address and password (stored only as a secure hash), the businesses you add, their products and settings, and the bank details you give for payouts.",
            "Accounts created before December 2026 may also hold a date of birth, nationality, gender, state, address, phone number and NIN, which we no longer ask for.",
          ],
        },
        {
          heading: "What we store about your customers",
          body: [
            "The messages they send your business on WhatsApp or Telegram, their chat identifier (such as a phone number or Telegram ID), the name their chat app shares, their feedback, and the payments they make through checkout links.",
          ],
        },
        {
          heading: "How we use it",
          body: [
            "To run the service: answering customers with the AI agent, showing conversations in your Inbox, creating payment links and showing analytics. We do not sell personal data.",
          ],
        },
        {
          heading: "Who we share it with",
          body: [
            "Service providers that make Forr work: Groq (AI replies), Twilio and Telegram (messaging), Paystack (payments) and our email provider. They receive only what they need for their part.",
          ],
        },
        {
          heading: "Security",
          body: [
            "Channel credentials are stored encrypted, passwords are hashed, and incoming webhooks are checked to come from Twilio and Paystack.",
          ],
        },
        {
          heading: "Your rights",
          body: [
            "Under Nigeria's Data Protection Act you can ask to see, correct or delete your personal data. Contact us through the contact page.",
          ],
        },
      ]}
    />
  );
}
