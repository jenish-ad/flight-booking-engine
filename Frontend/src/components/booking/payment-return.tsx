"use client";
import { btn, btnSecondary } from "@/lib/styles";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import Notice from "@/components/ui/notice";
import { api, ApiError, loginUrl } from "@/lib/api/client";
import { clearDraft } from "@/lib/booking/draft";
import type { PaymentResult } from "@/lib/types";

// Pages eSewa and Khalti send the customer back to.

// eSewa sends the customer here with ?data=... after they pay. The server checks
// it with eSewa, books the flight, and we move on to the confirmation page.
export function EsewaSuccess({ data }: { data: string | null }) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(data ? null : "eSewa didn't send a payment confirmation.");
  // Effects run twice in development; the payment must only be verified once.
  const started = useRef(false);

  useEffect(() => {
    if (!data || started.current) return;
    started.current = true;
    api<PaymentResult>("/payments/esewa/verify", { method: "POST", json: { data } })
      .then((result) => {
        clearDraft(result.offer_id);
        router.replace(`/booking/confirmation/${result.order_id}`);
      })
      .catch((caught) => {
        if (caught instanceof ApiError && caught.status === 401) {
          router.replace(loginUrl());
          return;
        }
        setError(caught instanceof Error ? caught.message : "The payment could not be confirmed.");
      });
  }, [data, router]);

  if (error) {
    return (
      <Notice
        tone="error"
        title="We couldn't confirm your booking"
        action={<Link href="/trips" className={`${btn} ${btnSecondary}`}>My trips</Link>}
      >
        {error}
      </Notice>
    );
  }
  return (
    <Notice title="Confirming your eSewa payment…">
      We&apos;re checking the payment with eSewa and booking your flight. Please don&apos;t close this page.
    </Notice>
  );
}

// eSewa sends the customer here when they cancel or the payment fails.
export function EsewaFailure({ transactionUuid }: { transactionUuid: string | null }) {
  const [offerId, setOfferId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const started = useRef(false);

  useEffect(() => {
    if (!transactionUuid || started.current) return;
    started.current = true;
    api<PaymentResult>(`/payments/esewa/${encodeURIComponent(transactionUuid)}/cancel`, { method: "POST" })
      .then((result) => setOfferId(result.offer_id))
      .catch((caught) => {
        // 409: eSewa says it was paid after all; show the server's message.
        if (caught instanceof ApiError && caught.status === 409) setError(caught.message);
      });
  }, [transactionUuid]);

  if (error) {
    return <Notice tone="error" title="Please contact us about this payment">{error}</Notice>;
  }
  return <PaymentNotCompleted provider="eSewa" offerId={offerId} />;
}

function PaymentNotCompleted({ provider, offerId }: { provider: string; offerId: string | null }) {
  return (
    <Notice
      tone="warning"
      title="The payment wasn't completed"
      action={
        offerId ? (
          <Link href={`/booking/${offerId}/review`} className={`${btn} ${btnSecondary}`}>Try again</Link>
        ) : (
          <Link href="/flights" className={`${btn} ${btnSecondary}`}>Search flights</Link>
        )
      }
    >
      The payment was cancelled or {provider} couldn&apos;t take it. Nothing was charged and nothing was booked.
    </Notice>
  );
}

// Khalti sends the customer here with ?pidx=... whether they paid or cancelled.
// Its query string isn't signed, so only the server's lookup decides.
export function KhaltiReturn({ pidx }: { pidx: string | null }) {
  const router = useRouter();
  const [failedOffer, setFailedOffer] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(pidx ? null : "Khalti didn't send a payment reference.");
  const started = useRef(false);

  useEffect(() => {
    if (!pidx || started.current) return;
    started.current = true;
    api<PaymentResult>("/payments/khalti/verify", { method: "POST", json: { pidx } })
      .then((result) => {
        if (result.status === "complete" && result.order_id) {
          clearDraft(result.offer_id);
          router.replace(`/booking/confirmation/${result.order_id}`);
        } else {
          setFailedOffer(result.offer_id);
        }
      })
      .catch((caught) => {
        if (caught instanceof ApiError && caught.status === 401) {
          router.replace(loginUrl());
          return;
        }
        setError(caught instanceof Error ? caught.message : "The payment could not be confirmed.");
      });
  }, [pidx, router]);

  if (failedOffer) return <PaymentNotCompleted provider="Khalti" offerId={failedOffer} />;
  if (error) {
    return (
      <Notice
        tone="error"
        title="We couldn't confirm your booking"
        action={<Link href="/trips" className={`${btn} ${btnSecondary}`}>My trips</Link>}
      >
        {error}
      </Notice>
    );
  }
  return (
    <Notice title="Confirming your Khalti payment…">
      We&apos;re checking the payment with Khalti and booking your flight. Please don&apos;t close this page.
    </Notice>
  );
}
