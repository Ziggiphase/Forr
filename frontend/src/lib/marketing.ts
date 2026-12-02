// Copy for the public site. Every claim here must be true of the product today:
// check with the code before adding a feature, number or channel.
import type { ChatLine } from "@/components/marketing/ChatMock";
import type { FaqItem } from "@/components/marketing/Faq";

export type FeatureContent = {
  eyebrow: string;
  headline: string;
  intro: string;
  benefits: { title: string; text: string }[];
  steps: string[];
  chat: { business: string; lines: ChatLine[] };
};

export const features: Record<string, FeatureContent> = {
  "ai-agent": {
    eyebrow: "AI agent",
    headline: "A sales assistant that never logs off",
    intro:
      "Forr's agent answers your customers on WhatsApp and Telegram, using only your products, prices and policies. When it can't help, it hands the chat to you instead of guessing.",
    benefits: [
      { title: "Answers from your catalogue", text: "Prices, stock and descriptions come straight from your product list, so the agent never makes them up." },
      { title: "Sounds like your shop", text: "Set the tone in your own words: formal, friendly, or full of emojis." },
      { title: "Knows your policies", text: "Delivery fees, opening hours and returns are answered from the facts you give it." },
      { title: "Hands over when it should", text: "Questions it can't answer go to you, and the customer is told someone will reply shortly." },
    ],
    steps: ["Add your products and business facts", "Choose how the agent should sound", "Turn the agent on and connect a channel"],
    chat: {
      business: "Ada's Closet",
      lines: [
        { from: "customer", text: "Do you deliver to Ibadan?" },
        { from: "agent", text: "Yes! Delivery outside Lagos is ₦3,000 and takes 2–3 days." },
        { from: "customer", text: "Can I return it if it doesn't fit?" },
        { from: "agent", text: "You can return unworn items within 7 days for an exchange." },
      ],
    },
  },
  inbox: {
    eyebrow: "Inbox",
    headline: "Every chat, one place",
    intro:
      "See what customers are asking and what the agent answered. Step in on any conversation, then hand it back to the AI when you're done.",
    benefits: [
      { title: "WhatsApp and Telegram together", text: "Conversations from both channels sit in one list, newest first." },
      { title: "Know what needs you", text: "Chats the agent escalated are marked so you can answer them first." },
      { title: "Take over in one click", text: "Reply yourself whenever you want; the agent stays quiet until you hand it back." },
      { title: "Customer feedback", text: "After a chat is resolved, customers can rate it with a thumbs up or down." },
    ],
    steps: ["Connect WhatsApp or Telegram", "Watch conversations arrive as customers write", "Reply yourself when a chat needs a person"],
    chat: {
      business: "Mama T's Kitchen",
      lines: [
        { from: "customer", text: "Can you cater for 80 guests next Saturday?" },
        { from: "agent", text: "Thanks for your patience. I've passed this to the team, and someone will reply here shortly." },
        { from: "customer", text: "Okay, thank you" },
      ],
    },
  },
  "catalogue-checkout": {
    eyebrow: "Catalogue & checkout",
    headline: "From question to payment, inside the chat",
    intro:
      "Upload your products once. When a customer is ready to buy, the agent sends a Paystack payment link for exactly what they ordered, priced from your catalogue.",
    benefits: [
      { title: "Upload what you already have", text: "Import products from a CSV or Excel file, or add them one by one." },
      { title: "Prices you control", text: "The total is worked out from your catalogue on our servers, never typed by the AI." },
      { title: "Paid in naira, by Paystack", text: "Customers pay by card, transfer or USSD on Paystack's secure page." },
      { title: "Money to your bank", text: "Add your bank account once and customer payments settle to you." },
    ],
    steps: ["Upload or add your products", "Add the bank account you want paid into", "Let the agent send payment links when customers buy"],
    chat: {
      business: "Gadget Hub",
      lines: [
        { from: "customer", text: "I'll take 2 of the 20W chargers" },
        { from: "agent", text: "Great choice! 2 × 20W fast charger comes to ₦17,000. Here's your payment link:" },
        { from: "checkout", text: "Secure payment by Paystack", amount: "₦17,000" },
      ],
    },
  },
  analytics: {
    eyebrow: "Analytics",
    headline: "See what your customers ask, and how fast they get answers",
    intro: "Track conversations, how often the agent needs you, how quickly customers hear back, and how happy they are.",
    benefits: [
      { title: "Conversations over time", text: "Daily chats and unique customers for the last 7, 30 or 90 days." },
      { title: "Escalation rate", text: "How often the agent hands a chat to you, so you know what to teach it next." },
      { title: "Response times", text: "The agent's average reply time next to yours." },
      { title: "Satisfaction and usage", text: "Thumbs up and down from customers, and the AI usage behind every reply." },
    ],
    steps: ["Connect a channel and turn the agent on", "Let conversations come in", "Open Analytics to see the trends"],
    chat: {
      business: "Glow Studio",
      lines: [
        { from: "customer", text: "Do you have a slot for braids on Friday?" },
        { from: "agent", text: "We're open 9am to 7pm on Fridays. I'll pass your booking to the team to confirm a time." },
      ],
    },
  },
};

export type IndustryContent = {
  intro: string;
  problem: string;
  uses: { title: string; text: string }[];
  chat: { business: string; lines: ChatLine[] };
};

export const industryContent: Record<string, IndustryContent> = {
  "retail-fashion": {
    intro: "Answer sizing, delivery and price questions on WhatsApp, and close the sale with a payment link.",
    problem: "Fashion customers ask the same questions all day: is it in stock, what sizes, how much is delivery. Every slow reply is a sale that walks away.",
    uses: [
      { title: "Stock and sizes", text: "The agent answers from your product list, including what's out of stock." },
      { title: "Delivery and returns", text: "Your delivery fees and exchange policy, given the same way every time." },
      { title: "Pay in the chat", text: "Customers get a Paystack link for exactly what they ordered." },
    ],
    chat: features["ai-agent"].chat,
  },
  "food-restaurants": {
    intro: "Take menu questions and orders while your kitchen stays busy.",
    problem: "When the kitchen is full, nobody has time to answer the phone. Customers want the menu, prices and opening hours now.",
    uses: [
      { title: "Menu and prices", text: "Upload your menu as products and the agent answers from it." },
      { title: "Hours and delivery areas", text: "Opening times and delivery fees answered instantly." },
      { title: "Big orders go to you", text: "Catering and special requests are handed to a person." },
    ],
    chat: features.inbox.chat,
  },
  "beauty-wellness": {
    intro: "Answer price and availability questions, and pass booking requests to your team.",
    problem: "Salons and spas lose bookings when messages wait until the end of the day.",
    uses: [
      { title: "Price list on demand", text: "Services and prices answered from your list." },
      { title: "Opening hours", text: "Customers know when you're open without calling." },
      { title: "Bookings to your team", text: "Requests for a specific time are handed to you to confirm." },
    ],
    chat: features.analytics.chat,
  },
  "electronics-gadgets": {
    intro: "Give exact prices and stock on every model, and send a payment link when they decide.",
    problem: "Gadget buyers compare models and prices across many sellers. The one who answers first, accurately, usually wins.",
    uses: [
      { title: "Exact prices", text: "Prices come from your catalogue, never from the AI's guess." },
      { title: "Stock you can trust", text: "Out-of-stock items are flagged so customers aren't let down." },
      { title: "Checkout in chat", text: "A Paystack link for the exact items and quantity." },
    ],
    chat: features["catalogue-checkout"].chat,
  },
};

export const homeFaqs: FaqItem[] = [
  { q: "Which chat apps does Forr work with?", a: "WhatsApp (through Twilio) and Telegram today. Instagram and Facebook are planned." },
  { q: "Will the AI make up prices or answers?", a: "No. It answers only from your products and the business facts you give it. Prices for payment links are worked out on our servers from your catalogue. Anything it can't answer is handed to you." },
  { q: "Can I reply to customers myself?", a: "Yes. Open any conversation in the Inbox, take over from the agent, and hand it back when you're done. You can also switch the agent off for a whole business." },
  { q: "How do customers pay?", a: "The agent sends a Paystack payment link. Customers pay on Paystack's secure page, and the money settles to the bank account you add." },
  { q: "What happens when I reach my plan's limit?", a: "The agent pauses for new conversations and you get a notification. Upgrade your plan and paused conversations go back to the agent." },
];

export const pricingFaqs: FaqItem[] = [
  { q: "What counts as a conversation?", a: "Each new customer who messages your business on a channel counts once, in the month they first write. Later messages from the same customer on that channel don't count again." },
  { q: "Is the price per business?", a: "Yes. Each business you add has its own plan, inbox and agent." },
  { q: "Does Forr take a cut of my sales?", a: "No. Forr only charges the monthly plan. Customer payments go to your bank account minus Paystack's standard fee (1.5% + ₦100, with the ₦100 waived under ₦2,500 and the fee capped at ₦2,000). The order page shows the fee and what you received." },
  { q: "Do I need a card to start?", a: "No. Every business starts on the Free plan. You only pay when you upgrade, through Paystack." },
  { q: "Are features different between plans?", a: "No. Every plan includes the AI agent, Inbox, catalogue, checkout links and Analytics. Plans differ only in how many conversations a month they include." },
];

export const comparison: { need: string; forr: string; staff: string; manual: string }[] = [
  { need: "Replies at 2am", forr: "Yes, instantly", staff: "Only with night shifts", manual: "When you wake up" },
  { need: "Same answer every time", forr: "From your catalogue and policies", staff: "Depends on who replies", manual: "Depends on your day" },
  { need: "Payment link in the chat", forr: "Built in (Paystack)", staff: "Sent by hand", manual: "Sent by hand" },
  { need: "Hands hard questions to you", forr: "Yes, and tells the customer", staff: "Yes", manual: "Not applicable" },
  { need: "Monthly cost", forr: "From ₦0", staff: "A salary", manual: "Your time" },
];
