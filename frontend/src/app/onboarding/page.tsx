import type { Metadata } from "next";
import { Suspense } from "react";
import Onboarding from "@/components/app/onboarding/Onboarding";

export const metadata: Metadata = { title: "Set up your business", robots: { index: false } };

export default function OnboardingPage() {
  return (
    <Suspense>
      <Onboarding />
    </Suspense>
  );
}
