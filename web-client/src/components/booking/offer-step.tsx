"use client";
import { btn, btnPrimary, panel } from "@/lib/styles";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import Notice from "@/components/ui/notice";
import Spinner from "@/components/ui/spinner";
import { api, ApiError, loginUrl } from "@/lib/api/client";
import { useBookingDraft } from "@/lib/booking/draft";
import type { PriceConfirmResponse } from "@/lib/types";

type State =
  | { status: "loading" }
  | { status: "expired" }
  | { status: "error"; message: string };

export default function OfferStep({
  offerId,
  expectedAmount,
  expectedCurrency,
}: {
  offerId: string;
  expectedAmount?: string;
  expectedCurrency?: string;
}) {
  const router = useRouter();
  const [draft, updateDraft] = useBookingDraft(offerId);
  const [state, setState] = useState<State>({ status: "loading" });
  const started = useRef(false);

  // When returning to this step, use the last confirmed price as the fallback.
  const amount = expectedAmount ?? draft?.priced?.offer.total_amount;
  const currency = expectedCurrency ?? draft?.priced?.offer.total_currency;
  const missing = draft !== undefined && (!amount || !currency);

  useEffect(() => {
    // Wait for the saved draft before checking the price, and only start once.
    if (draft === undefined || missing || started.current) return;
    started.current = true;

    api<PriceConfirmResponse>(`/offers/${offerId}/price`, {
      method: "POST",
      json: { expected_amount: amount, expected_currency: currency },
    })
      .then((priced) => {
        updateDraft((current) => ({ ...current, priced }));
        // No page of its own: go straight on to travellers. replace() keeps this
        // step out of history, so Back from travellers returns to the results.
        // A changed fare or a passport warning is shown again on the review page.
        router.replace(`/booking/${offerId}/passengers`);
      })
      .catch((error: unknown) => {
        if (error instanceof ApiError && error.status === 401) {
          router.replace(loginUrl());
        } else if (error instanceof ApiError && error.status === 410) {
          setState({ status: "expired" });
        } else {
          setState({ status: "error", message: error instanceof Error ? error.message : "Pricing failed." });
        }
      });
  }, [draft, missing, amount, currency, offerId, updateDraft, router]);

  if (missing) {
    return (
      <Notice tone="warning" title="Start from your search results" action={<Link href="/flights" className={`${btn} ${btnPrimary}`}>Search flights</Link>}>
        Choose a flight from the results so we know which fare you saw.
      </Notice>
    );
  }

  if (state.status === "expired") {
    return (
      <Notice tone="error" title="This fare is no longer available" action={<Link href="/flights" className={`${btn} ${btnPrimary}`}>Search again</Link>}>
        The airline released it. Search again to see current prices.
      </Notice>
    );
  }

  if (state.status === "error") {
    return <Notice tone="error" title="We couldn't confirm this fare">{state.message}</Notice>;
  }

  // Still checking, or on the way to travellers.
  return (
    <div className={`${panel} grid place-items-center px-6 py-16`}>
      <Spinner label="Checking the latest fare with the airline…" />
    </div>
  );
}
