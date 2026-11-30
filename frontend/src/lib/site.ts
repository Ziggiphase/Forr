// Navigation data for the site, taken from the Site Blueprint (section 3: page tree).
// Change the blueprint first, then this file.

export type NavItem = { href: string; label: string; blurb?: string };

export const productPages = [
  { slug: "ai-agent", label: "AI agent", blurb: "Answers customers and sells for you, day and night" },
  { slug: "inbox", label: "Inbox", blurb: "Every WhatsApp and Telegram chat in one place" },
  { slug: "catalogue-checkout", label: "Catalogue & checkout", blurb: "Your products, with payment links sent in chat" },
  { slug: "analytics", label: "Analytics", blurb: "See what customers ask and what sells" },
] as const;

export const industries = [
  { slug: "retail-fashion", label: "Retail & fashion" },
  { slug: "food-restaurants", label: "Food & restaurants" },
  { slug: "beauty-wellness", label: "Beauty & wellness" },
  { slug: "electronics-gadgets", label: "Electronics & gadgets" },
] as const;

export const helpTopics = ["Getting started", "Channels", "AI agent", "Billing"] as const;

export const footerLinks: { title: string; links: NavItem[] }[] = [
  { title: "Product", links: productPages.map((p) => ({ href: `/product/${p.slug}`, label: p.label })) },
  { title: "Industries", links: industries.map((i) => ({ href: `/industries/${i.slug}`, label: i.label })) },
  {
    title: "Company",
    links: [
      { href: "/pricing", label: "Pricing" },
      { href: "/why-forr", label: "Why Forr" },
      { href: "/resources/help", label: "Help centre" },
      { href: "/contact", label: "Contact" },
    ],
  },
  {
    title: "Legal",
    links: [
      { href: "/terms", label: "Terms" },
      { href: "/privacy", label: "Privacy" },
    ],
  },
];

export const plans = [
  { tier: "free", name: "Free", price: "₦0", conversations: "50 conversations a month" },
  { tier: "pro", name: "Pro", price: "₦10,000", conversations: "500 conversations a month" },
  { tier: "premium", name: "Premium", price: "₦50,000", conversations: "5,000 conversations a month" },
] as const;

// Pages inside one business, in sidebar order. "" is the Overview.
export const businessTabs = [
  { segment: "", label: "Overview" },
  { segment: "inbox", label: "Inbox" },
  { segment: "products", label: "Products" },
  { segment: "agent", label: "AI Agent" },
  { segment: "channels", label: "Channels" },
  { segment: "orders", label: "Orders" },
  { segment: "analytics", label: "Analytics" },
  { segment: "billing", label: "Billing" },
  { segment: "settings", label: "Settings" },
] as const;

export const businessPath = (id: string, segment = "") =>
  segment ? `/dashboard/businesses/${id}/${segment}` : `/dashboard/businesses/${id}`;
