"use client";
import { box } from "@/lib/styles";

import { usePathname, useRouter } from "next/navigation";

import { AirlineLogo } from "@/components/flights/offer-card";
import { clearDraft, seatsTotal, selectedSeatList, useBookingDraft } from "@/lib/booking/draft";
import { useSeatAvailability } from "@/lib/booking/seat-maps";
import { addMoney, airportCode, formatMoney, travellersLabel, wallDate, wallTime } from "@/lib/format";

import ExpiryCountdown from "./expiry-countdown";
import { PASSENGER_FORM_ID } from "./passenger-step";
import { SEAT_FORM_ID } from "./seat-step";

const card = box;

export default function BookingSummary({ offerId }: { offerId: string }) {
  const [draft] = useBookingDraft(offerId);
  const pathname = usePathname();
  const router = useRouter();
  const offer = draft?.priced?.offer;
  // On the travellers and seat steps the summary carries the step's buttons.
  // On travellers the main one says where it leads: seats, or straight to
  // review when the airline offers no seat choice.
  const onTravellers = pathname.endsWith("/passengers");
  const onSeats = pathname.endsWith("/seats");
  const seatAvailability = useSeatAvailability(offerId, onTravellers && Boolean(offer));

  // Nothing to summarise until the fare is confirmed (the step shows a spinner meanwhile).
  if (!offer) return null;

  const seats = selectedSeatList(draft);
  const seatAmount = seatsTotal(draft);
  const currency = offer.total_currency;
  const firstSegment = offer.slices[0]?.segments[0];
  const flightNumber = firstSegment ? `${firstSegment.marketing_carrier.iata_code ?? ""} ${firstSegment.flight_number}` : "";

  function cancel() {
    clearDraft(offerId);
    router.push("/flights");
  }

  return (
    // Sticks beside the form on large screens while the travellers scroll past.
    // top-30 (120px) is exactly where it starts: the 64px navbar plus the page's
    // 56px top padding, so it never shifts before locking. On a short window it
    // scrolls inside itself rather than being cut off.
    <aside className={`${card} grid content-start gap-5 overflow-x-hidden p-6 lg:sticky lg:top-30 lg:max-h-[calc(100svh-8.5rem)] lg:overflow-y-auto`}>
      <div className="grid gap-1">
        <h2 className="font-sporting text-[26px] leading-tight font-bold text-balance">Your trip</h2>
        <ExpiryCountdown expiresAt={offer.expires_at} />
      </div>

      <div className="grid gap-2">
        {offer.slices.map((slice) => (
          <div key={slice.id} className="grid grid-cols-[1fr_auto_1fr] items-start gap-3 rounded-md bg-[#f1e4da]/80 px-4 py-3">
            <div className="grid gap-0.5">
              <span className="text-[20px] leading-none font-semibold">{airportCode(slice.origin)}</span>
              <span className="text-[12px] text-[#6f625a]">
                {wallDate(slice.departing_at)}, {wallTime(slice.departing_at)}
              </span>
            </div>
            <svg viewBox="0 0 24 24" className="mt-0.5 size-4.5 text-ink" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-label="to">
              <path d="M5 12h14M13 6l6 6-6 6" />
            </svg>
            <div className="grid justify-items-end gap-0.5 text-right">
              <span className="text-[20px] leading-none font-semibold">{airportCode(slice.destination)}</span>
              <span className="text-[12px] text-[#6f625a]">
                {wallDate(slice.arriving_at)}, {wallTime(slice.arriving_at)}
              </span>
            </div>
          </div>
        ))}
      </div>

      <div className="flex items-center gap-3 border-b border-[#e6d6cc] pb-5">
        <AirlineLogo airline={offer.airline} />
        <div className="grid gap-0.5 text-[14px] leading-tight">
          <span className="font-semibold">{offer.airline.name}</span>
          {flightNumber && <span className="text-[13px] text-[#6f625a]">{flightNumber}</span>}
        </div>
      </div>

      <dl className="grid gap-2 text-[14px]">
        <div className="flex justify-between gap-4">
          <dt className="text-[#6f625a]">Fare, {travellersLabel(offer.passengers)}</dt>
          <dd className="font-medium tabular-nums">{formatMoney(offer.total_amount, currency)}</dd>
        </div>
        {seats.length > 0 && (
          <div className="flex justify-between gap-4">
            <dt className="text-[#6f625a]">
              {seats.length} {seats.length === 1 ? "seat" : "seats"}
            </dt>
            <dd className="font-medium tabular-nums">{Number(seatAmount) ? formatMoney(seatAmount, currency) : "Free"}</dd>
          </div>
        )}
        {/* The total sits on a full-width band */}
        <div className="-mx-6 mt-2 flex items-baseline justify-between gap-4 bg-[#f1e4da]/80 px-6 py-3.5">
          <dt className="font-sporting text-[20px] font-bold">Total</dt>
          <dd className="text-[22px] font-semibold tabular-nums">{formatMoney(addMoney(offer.total_amount, seatAmount), currency)}</dd>
        </div>
      </dl>

      {(onTravellers || onSeats) && (
        <div className="grid gap-2.5">
          {onTravellers && seatAvailability === "unavailable" && (
            <p className="flex items-center gap-2 text-[13px] text-[#6f625a]">
              <svg viewBox="0 0 24 24" className="size-4 shrink-0" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
                <circle cx="12" cy="12" r="9" />
                <path d="M12 8v5M12 16.5v.5" />
              </svg>
              Seat selection isn&apos;t available for this flight.
            </p>
          )}
          <button
            type="submit"
            form={onSeats ? SEAT_FORM_ID : PASSENGER_FORM_ID}
            className="flex h-12 cursor-pointer items-center justify-center gap-2 rounded-md bg-brown text-[15px] font-semibold text-cream transition-colors hover:bg-brown-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
          >
            {onSeats || seatAvailability === "unavailable" ? "Continue to review" : "Continue to seats"}
            <svg viewBox="0 0 24 24" className="size-4.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M5 12h14M13 6l6 6-6 6" />
            </svg>
          </button>
          <button
            type="button"
            onClick={cancel}
            className="flex h-12 cursor-pointer items-center justify-center rounded-md bg-[#f7dcd5] font-serif text-[17px] font-semibold text-danger transition-[background-color,scale] hover:bg-[#f2cdc4] active:scale-[0.98] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-danger motion-reduce:transition-none"
          >
            Cancel booking
          </button>
        </div>
      )}
    </aside>
  );
}
