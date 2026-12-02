// Help centre articles. Page paths refer to the app as laid out in the Site Blueprint.
// Keep each article true to the product: check the code before changing steps.
import type { helpTopics } from "./site";

export type HelpArticle = {
  slug: string;
  topic: (typeof helpTopics)[number];
  title: string;
  summary: string;
  intro: string;
  steps?: string[];
  notes?: string[];
};

export const helpArticles: HelpArticle[] = [
  {
    slug: "create-your-account",
    topic: "Getting started",
    title: "Create your account and first business",
    summary: "Sign up, verify your email and add the business your agent will work for.",
    intro: "You need one Forr account. Inside it you can run several businesses, each with its own agent, inbox and plan.",
    steps: [
      "Go to Start free trial and enter your name, email and a password of at least 8 characters.",
      "Open the verification email from Forr and click the link. The link works for 24 hours.",
      "Log in. You'll be guided through creating your first business: its name, type and a short description.",
    ],
    notes: ["Didn't get the email? Check your spam folder, or log in and choose to resend the verification email."],
  },
  {
    slug: "turn-on-your-agent",
    topic: "Getting started",
    title: "Turn on your AI agent",
    summary: "Switch the agent on for a business so it starts answering customers.",
    intro: "Each business has its own on/off switch for the AI agent. When it's off, every new message waits for you in the Inbox.",
    steps: [
      "Open your business and go to AI Agent.",
      "Add your business facts and choose a tone (see Teach your agent about your business).",
      "Switch the agent on and save.",
      "Make sure at least one channel is connected, so messages can reach it.",
    ],
  },
  {
    slug: "connect-telegram",
    topic: "Channels",
    title: "Connect a Telegram bot",
    summary: "Create a bot with BotFather and paste its token into Forr.",
    intro: "Customers message your Telegram bot, and Forr answers through it.",
    steps: [
      "In Telegram, open a chat with @BotFather and send /newbot.",
      "Choose a display name, then a username that ends in \"bot\".",
      "BotFather replies with a token that looks like 123456789:ABCdef…. Copy it.",
      "In Forr, open your business, go to Channels, paste the token under Telegram and connect. Forr checks it and starts listening straight away: there is nothing to set up in Telegram.",
    ],
    notes: ["Keep the token private: anyone with it can control your bot. Forr stores it encrypted."],
  },
  {
    slug: "connect-whatsapp",
    topic: "Channels",
    title: "Connect WhatsApp with Twilio",
    summary: "Link your Twilio account so WhatsApp messages reach Forr.",
    intro: "Forr receives WhatsApp messages through Twilio. You need a Twilio account with WhatsApp set up (the Twilio sandbox works for testing).",
    steps: [
      "In the Twilio console, copy your Account SID and Auth Token.",
      "In Forr, open your business, go to Channels, and enter them under WhatsApp.",
      "Copy the webhook address Forr shows you.",
      "In Twilio's WhatsApp settings, paste it into \"When a message comes in\" and save.",
      "Send a WhatsApp message to your Twilio number to check the agent replies.",
    ],
    notes: ["Forr checks every incoming message is really from Twilio, using your Auth Token."],
  },
  {
    slug: "teach-your-agent",
    topic: "AI agent",
    title: "Teach your agent about your business",
    summary: "Add products, business facts and a tone so answers are accurate.",
    intro: "The agent answers only from what you give it. The more complete your products and facts, the fewer chats it needs to hand to you.",
    steps: [
      "Add your products in Products, by hand or by uploading a CSV or Excel file (the upload screen shows the layout and has templates). Check the preview before importing.",
      "In AI Agent, fill in delivery fees, returns policy and opening hours.",
      "Describe the tone you want in your own words, for example \"friendly and short, with the odd emoji\".",
    ],
    notes: ["Prices in payment links always come from your product list, never from the AI."],
  },
  {
    slug: "when-the-agent-hands-over",
    topic: "AI agent",
    title: "When the agent hands a chat to you",
    summary: "What happens when the agent can't answer, and how to take over.",
    intro: "If a customer asks something the agent can't answer from your information, it hands the chat to you instead of guessing.",
    steps: [
      "The customer is told someone from your team will reply shortly.",
      "The conversation is marked \"Needs you\" in the Inbox. Check the Needs human filter to see every chat waiting for you.",
      "Reply from the Inbox. When you're done, hand the conversation back to the agent.",
    ],
  },
  {
    slug: "plans-and-limits",
    topic: "Billing",
    title: "Plans and conversation limits",
    summary: "What each plan includes and what happens at the limit.",
    intro:
      "Each business has its own plan: Free (50 conversations a month), Pro (₦10,000, 500) or Premium (₦50,000, 5,000). Every plan has every feature.",
    notes: [
      "A conversation is counted the first time a new customer messages your business on a channel.",
      "When you reach the limit, the agent pauses for new conversations and you get a notification and an email.",
      "After you upgrade, paused conversations go back to the agent automatically.",
    ],
  },
  {
    slug: "upgrade-your-plan",
    topic: "Billing",
    title: "Upgrade your plan",
    summary: "Move a business to Pro or Premium with Paystack.",
    intro: "Upgrades are paid through Paystack and apply to one business.",
    steps: [
      "Open the business and go to Billing.",
      "Choose Pro or Premium.",
      "Pay on Paystack's secure page. You'll come back to Forr when it's done.",
    ],
  },
];

export const findArticle = (slug: string) => helpArticles.find((a) => a.slug === slug);
