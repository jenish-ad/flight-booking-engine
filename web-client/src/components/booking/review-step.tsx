"use client";
import { textLink, btnBase, btn, btnPrimary, btnSecondary } from "@/lib/styles";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { FlightCard } from "@/components/flights/offer-card";
import Notice from "@/components/ui/notice";
import { walletNames, type PaymentMethod } from "@/data/mockPayment";
import { api, ApiError, loginUrl } from "@/lib/api/client";
import { clearDraft, seatsTotal, selectedSeatList, useBookingDraft, type BookingDraft } from "@/lib/booking/draft";
import { useSeatAvailability } from "@/lib/booking/seat-maps";
import { addMoney, airportCode, calendarDate, formatMoney, travellersLabel } from "@/lib/format";
import { submitEsewaForm } from "@/lib/payments/esewa";
import type { CreateOrderRequest, EsewaPaymentForm, KhaltiPaymentStart, OrderResponse } from "@/lib/types";

import PaymentMethodSelector from "./payment-method";
import { passengerLabels } from "./seat-step";
import StepGate from "./step-gate";

// The same soft card as the flight results.
const card = "rounded-md border border-[#efe1d8] bg-[#fbf1ec] shadow-[0_1px_2px_#6b3d1e0d]";

function Review({ draft, offerId }: { draft: BookingDraft; offerId: string }) {
  const router = useRouter();
  const [error, setError] = useState<{ message: string; seats: boolean } | null>(null);
  const [booking, setBooking] = useState(false);
  const [agreed, setAgreed] = useState(false);
  // Card and cash are mock and book straight away; eSewa and Khalti take payment first.
  const [paymentMethod, setPaymentMethod] = useState<PaymentMethod>("card");
  const booked = useRef(false);

  // The booking is done: forget its draft when we navigate away to the confirmation.
  useEffect(
    () => () => {
      if (booked.current) clearDraft(offerId);
    },
    [offerId],
  );
  const priced = draft.priced!;
  const offer = priced.offer;
  const labels = passengerLabels(draft);
  const seats = selectedSeatList(draft);
  const segments = offer.slices.flatMap((slice) => slice.segments);
  const total = addMoney(offer.total_amount, seatsTotal(draft));
  // No seat map from the airline: there's nothing to change, so hide the link.
  const seatAvailability = useSeatAvailability(offerId);

  async function book() {
    setBooking(true);
    setError(null);
    const order: CreateOrderRequest = {
      offer_id: offerId,
      passengers: draft.passengers,
      // Send only the fare; the backend adds current seat prices from the live seat map.
      amount: offer.total_amount,
      currency: offer.total_currency,
      services: seats.map((seat) => seat.serviceId),
    };
    try {
      if (paymentMethod === "esewa") {
        // The server prices the booking and signs the form; the flight is booked
        // when eSewa sends the customer back to /booking/esewa/success. The draft
        // is kept so a cancelled payment can come back to this page.
        const form = await api<EsewaPaymentForm>("/payments/esewa", { method: "POST", json: order });
        submitEsewaForm(form);
        return;
      }
      if (paymentMethod === "khalti") {
        // Khalti returns the customer to /booking/khalti/return?pidx=..., which
        // confirms the payment with Khalti and books the flight.
        const started = await api<KhaltiPaymentStart>("/payments/khalti", { method: "POST", json: order });
        window.location.assign(started.payment_url);
        return;
      }
      const created = await api<OrderResponse>("/orders", { method: "POST", json: order });
      // Leave first and clear the draft once this page has closed (see the
      // effect below). Clearing now would re-render this page with no fare and
      // flash "Confirm the fare first" before the confirmation page loads.
      booked.current = true;
      router.replace(`/booking/confirmation/${created.id}`);
    } catch (caught) {
      setBooking(false);
      if (caught instanceof ApiError && caught.status === 401) {
        router.replace(loginUrl());
        return;
      }
      const message = caught instanceof Error ? caught.message : "Booking failed.";
      setError({ message, seats: /seat/i.test(message) });
    }
  }

  return (
    <div className="grid gap-6">
      <h1 className="sr-only">Review and book</h1>

      <section className="grid gap-3">
        <h2 className="font-sporting text-xl text-balance">
          Flight
          <span className="ml-2 font-sans text-sm font-normal text-slate">
            {offer.slices.map((slice) => calendarDate(slice.departing_at.slice(0, 10))).join(" – ")}
          </span>
        </h2>
        <FlightCard offer={offer} />
      </section>

      <section className="grid gap-3">
        <div className="flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1">
          <h2 className="font-sporting text-xl text-balance">Travellers and seats</h2>
          <div className="flex gap-5">
            <Link href={`/booking/${offerId}/passengers`} className={textLink}>Edit travellers</Link>
            {seatAvailability !== "unavailable" && <Link href={`/booking/${offerId}/seats`} className={textLink}>Change seats</Link>}
          </div>
        </div>
        <ul className={`${card} divide-y divide-[#e6d6cc] px-5 sm:px-6`}>
          {draft.passengers.map((passenger, index) => (
            <li key={passenger.id} className="grid gap-2 py-4 text-[14px] sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center sm:gap-6">
              <div className="grid min-w-0 gap-1">
                <span className="text-[11px] font-medium tracking-[0.04em] text-[#6f625a] uppercase">Traveller {index + 1}</span>
                <p className="text-[16px] font-semibold capitalize">
                  {passenger.title}. {labels[index].label}
                </p>
                <p className="text-[13px] text-[#6f625a]">
                  Born {calendarDate(passenger.born_on)} · {passenger.email} · {passenger.phone_number}
                </p>
              </div>
              <p className="grid gap-1 sm:justify-items-end sm:text-right">
                {segments.map((segment) => {
                  const seat = draft.seats[segment.id]?.[passenger.id];
                  return (
                    <span key={segment.id} className="text-[13px] text-[#6f625a]">
                      {segments.length > 1 && `${airportCode(segment.origin)}–${airportCode(segment.destination)} · `}
                      {seat ? <span className="text-[16px] font-semibold text-ink">Seat {seat.designator}</span> : "Seat at check-in"}
                    </span>
                  );
                })}
              </p>
            </li>
          ))}
        </ul>
      </section>

      {priced.price_changed && (
        <Notice tone="warning" title="The fare has changed since you searched">
          It was {formatMoney(priced.previous_amount, priced.previous_currency)} and is now{" "}
          <strong>{formatMoney(offer.total_amount, offer.total_currency)}</strong>. Book only if the new price works for you.
        </Notice>
      )}

      {priced.passenger_identity_documents_required && (
        <Notice tone="warning" title="This airline asks for passport details">
          Voyage can&apos;t collect passport details yet, so the airline may reject this booking. Pick another flight if you can.
        </Notice>
      )}

      {error && (
        <Notice
          tone="error"
          title="The booking didn't go through"
          action={
            error.seats ? (
              <Link href={`/booking/${offerId}/seats`} className={`${btn} ${btnSecondary}`}>Choose seats again</Link>
            ) : /traveller/i.test(error.message) ? (
              <Link href={`/booking/${offerId}/passengers`} className={`${btn} ${btnSecondary}`}>Edit travellers</Link>
            ) : /already been booked|no longer available/i.test(error.message) ? (
              <Link href="/flights" className={`${btn} ${btnSecondary}`}>Search again</Link>
            ) : /price|offer/i.test(error.message) ? (
              <Link href={`/booking/${offerId}`} className={`${btn} ${btnSecondary}`}>Re-check fare</Link>
            ) : undefined
          }
        >
          {error.message} Nothing has been charged.
        </Notice>
      )}

      <section className="grid gap-3">
        <h2 className="font-sporting text-xl text-balance">Total to pay</h2>
        <div className={`${card} grid gap-4 px-5 py-5 sm:px-6`}>
          <div className="flex items-baseline justify-between gap-4 border-b border-[#e6d6cc] pb-4">
            <span className="text-[14px] text-[#6f625a]">
              Fare{seats.length > 0 && " and seats"}, {travellersLabel(offer.passengers)}
            </span>
            <span className="text-[24px] leading-none font-semibold tabular-nums">{formatMoney(total, offer.total_currency)}</span>
          </div>
          <PaymentMethodSelector value={paymentMethod} onChange={setPaymentMethod} />
          <label className="flex cursor-pointer items-start gap-3 text-[14px]">
            <input
              type="checkbox"
              className="mt-0.5 grid size-4.5 shrink-0 cursor-pointer appearance-none place-content-center rounded-[4px] border border-[#d9c6ba] bg-white transition-colors before:hidden before:h-2 before:w-1 before:-translate-y-px before:rotate-45 before:border-r-2 before:border-b-2 before:border-cream checked:border-brown checked:bg-brown checked:before:block hover:border-brown/60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
              checked={agreed}
              onChange={(event) => setAgreed(event.target.checked)}
            />
            <span>The traveller names match their passports or IDs, and I accept the airline&apos;s fare rules.</span>
          </label>
          <button type="button" className={`${btnBase} ${btnPrimary} w-full rounded-md px-5 py-3 sm:w-auto sm:justify-self-end`} disabled={!agreed || booking} onClick={book}>
            {walletNames[paymentMethod]
              ? booking
                ? `Opening ${walletNames[paymentMethod]}…`
                : `Continue to ${walletNames[paymentMethod]}`
              : booking
                ? "Booking with the airline…"
                : `Book for ${formatMoney(total, offer.total_currency)}`}
          </button>
        </div>
      </section>
    </div>
  );
}

export default function ReviewStep({ offerId }: { offerId: string }) {
  const [draft] = useBookingDraft(offerId);
  return (
    <StepGate draft={draft} offerId={offerId} needsPassengers>
      {(ready) =>
        ready.seatsReviewed ? (
          <Review draft={ready} offerId={offerId} />
        ) : (
          <Notice tone="warning" title="Choose seats or skip them first" action={<Link href={`/booking/${offerId}/seats`} className={`${btn} ${btnSecondary}`}>Go to seats</Link>} />
        )
      }
    </StepGate>
  );
}
