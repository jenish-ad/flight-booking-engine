"use client";
import { btn, btnPrimary, btnSecondary } from "@/lib/styles";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";

import Spinner from "@/components/ui/spinner";
import Notice from "@/components/ui/notice";
import type { BookingDraft } from "@/lib/booking/draft";

import { useSecondsLeft } from "./expiry-countdown";

export default function StepGate({
  draft,
  offerId,
  needsPassengers = false,
  children,
}: {
  draft: BookingDraft | null | undefined;
  offerId: string;
  needsPassengers?: boolean;
  children: (draft: BookingDraft) => ReactNode;
}) {
  const seconds = useSecondsLeft(draft?.priced?.offer.expires_at);

  if (draft === undefined) return <Spinner label="Loading your booking" />;

  // No confirmed fare in this tab (opened in a new tab, or Back after booking,
  // which clears the draft): there's nothing to continue, so return to search.
  if (!draft?.priced) return <BackToSearch />;

  if (seconds === 0) {
    return (
      <Notice
        tone="error"
        title="This fare has expired"
        action={
          <Link href="/flights" className={`${btn} ${btnPrimary}`}>
            Search again
          </Link>
        }
      >
        Airlines only hold a fare for a short time. Search again to get a fresh price.
      </Notice>
    );
  }

  if (needsPassengers && draft.passengers.length !== draft.priced.offer.passengers.length) {
    return (
      <Notice
        tone="warning"
        title="Add traveller details first"
        action={
          <Link href={`/booking/${offerId}/passengers`} className={`${btn} ${btnSecondary}`}>
            Add travellers
          </Link>
        }
      >
        Seats are assigned per traveller, so we need their names before you choose.
      </Notice>
    );
  }

  return <>{children(draft)}</>;
}

function BackToSearch() {
  const router = useRouter();
  useEffect(() => {
    router.replace("/flights");
  }, [router]);
  return <Spinner label="Taking you back to flight search…" />;
}
