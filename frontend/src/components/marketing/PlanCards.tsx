import { Check } from "lucide-react";
import { plans } from "@/lib/site";
import { ButtonLink } from "./ui";

// Every plan has the same features; only the monthly conversation limit differs (backend/app/core/plans.py).
const included = ["AI agent on WhatsApp and Telegram", "Inbox with human takeover", "Catalogue and file upload", "Paystack checkout links", "Analytics"];

export default function PlanCards() {
  return (
    <div className="grid gap-6 md:grid-cols-3">
      {plans.map((plan) => {
        const featured = plan.tier === "pro";
        return (
          <div
            key={plan.tier}
            className={`flex flex-col rounded-2xl border p-6 ${featured ? "border-coral bg-white shadow-xl shadow-coral/10" : "border-line bg-white"}`}
          >
            <div className="flex items-center justify-between">
              <h3 className="text-lg font-semibold text-ink">{plan.name}</h3>
              {featured && <span className="rounded-full bg-coral-tint px-3 py-1 text-xs font-semibold text-coral-hover">For growing shops</span>}
            </div>
            <p className="mt-4">
              <span className="text-4xl font-semibold tracking-tight text-ink">{plan.price}</span>
              <span className="text-slate"> / month</span>
            </p>
            <p className="mt-1 text-sm font-medium text-ink">{plan.conversations}</p>
            <ul className="mt-6 flex-1 space-y-3 text-sm text-slate">
              {included.map((f) => (
                <li key={f} className="flex gap-2">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-coral" aria-hidden />
                  {f}
                </li>
              ))}
            </ul>
            <ButtonLink href={`/signup?plan=${plan.tier}`} variant={featured ? "primary" : "secondary"} className="mt-8 w-full">
              {plan.tier === "free" ? "Start free" : `Start with ${plan.name}`}
            </ButtonLink>
          </div>
        );
      })}
    </div>
  );
}
