"use client";

import { useState } from "react";
import { orderRiderPhotoUrl } from "@/lib/delivery";

/** The rider's photo on the customer's pages, or their initials when there's none (or it fails to load). */
export default function RiderAvatar({ reference, name, photo, size }: { reference: string; name: string; photo: string | null; size: "sm" | "lg" }) {
  const [failed, setFailed] = useState(false);
  const box = size === "lg" ? "h-32 w-32 text-3xl" : "h-12 w-12 text-sm";
  if (photo && !failed)
    return (
      // eslint-disable-next-line @next/next/no-img-element -- served by the backend, already resized
      <img src={orderRiderPhotoUrl(reference, photo)} alt={`Photo of ${name}`} onError={() => setFailed(true)} className={`${box} shrink-0 rounded-full border border-line bg-mist object-cover`} />
    );
  const initials = name
    .split(/\s+/)
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();
  return (
    <span className={`${box} flex shrink-0 items-center justify-center rounded-full bg-ink font-semibold text-white`} aria-hidden>
      {initials}
    </span>
  );
}
