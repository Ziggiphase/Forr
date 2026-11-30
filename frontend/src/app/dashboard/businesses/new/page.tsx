"use client";

import { useRouter } from "next/navigation";
import BusinessForm from "@/components/app/BusinessForm";
import { Card, PageHeader } from "@/components/app/ui";
import { businessPath } from "@/lib/site";

export default function AddBusinessPage() {
  const router = useRouter();
  return (
    <div className="mx-auto w-full max-w-2xl space-y-6">
      <PageHeader title="Add a business" subtitle="Each business gets its own AI agent, inbox and plan." />
      <Card className="p-6">
        <BusinessForm
          submitLabel="Create business"
          // The app frame reloads the business list on navigation, so the switcher shows it straight away.
          onCreated={(b) => router.push(businessPath(b.id))}
        />
      </Card>
    </div>
  );
}
