import type { Metadata } from "next";
import AppFrame from "@/components/app/AppFrame";

// App pages are client components, so they share this title unless they set their own.
export const metadata: Metadata = { title: "Dashboard", robots: { index: false } };

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return <AppFrame>{children}</AppFrame>;
}
