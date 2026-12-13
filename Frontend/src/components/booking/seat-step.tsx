"use client";
import { textLink, btnBase, btnPrimary, btnSecondary, panel } from "@/lib/styles";

import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import Notice from "@/components/ui/notice";
import Spinner from "@/components/ui/spinner";
import { ApiError, loginUrl } from "@/lib/api/client";
import { useBookingDraft, type BookingDraft, type SelectedSeat } from "@/lib/booking/draft";
import { loadSeatMaps } from "@/lib/booking/seat-maps";
import { airportCode } from "@/lib/format";
import type { SeatMapsResponse } from "@/lib/types";

import SeatMap, { type SeatPassenger } from "./seat-map";
import StepGate from "./step-gate";

export const SEAT_FORM_ID = "seat-form";

type Load = { status: "loading" } | { status: "ready"; data: SeatMapsResponse } | { status: "error"; message: string };

export function passengerLabels(draft: BookingDraft): SeatPassenger[] {
  return draft.passengers.map((passenger, index) => {
    const name = `${passenger.given_name} ${passenger.family_name}`.trim();
    return {
      id: passenger.id,
      label: name || `Adult ${index + 1}`,
      initials: name ? `${passenger.given_name[0] ?? ""}${passenger.family_name[0] ?? ""}`.toUpperCase() : String(index + 1),
    };
  });
}

function SeatPicker({ draft, offerId }: { draft: BookingDraft; offerId: string }) {
  const router = useRouter();
  const [, updateDraft] = useBookingDraft(offerId);
  const [load, setLoad] = useState<Load>({ status: "loading" });
  const offer = draft.priced!.offer;
  const passengers = useMemo(() => passengerLabels(draft), [draft]);
  const [activePassenger, setActivePassenger] = useState(passengers[0]?.id ?? "");

  const segments = useMemo(() => offer.slices.flatMap((slice) => slice.segments), [offer]);
  const [segmentId, setSegmentId] = useState(segments[0]?.id ?? "");

  useEffect(() => {
    let active = true;
    loadSeatMaps(offerId)
      .then((data) => active && setLoad({ status: "ready", data }))
      .catch((error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 401) router.replace(loginUrl());
        else setLoad({ status: "error", message: error instanceof Error ? error.message : "Seat maps failed to load." });
      });
    return () => {
      active = false;
    };
  }, [offerId, router]);

  function select(passengerId: string, seat: SelectedSeat | null) {
    updateDraft((current) => {
      const forSegment = { ...(current.seats[segmentId] ?? {}) };
      if (seat) forSegment[passengerId] = seat;
      else delete forSegment[passengerId];
      return { ...current, seats: { ...current.seats, [segmentId]: forSegment } };
    });
    // Move on to the next traveller still without a seat on this flight.
    if (seat) {
      const taken = { ...(draft.seats[segmentId] ?? {}), [passengerId]: seat };
      const next = passengers.find((passenger) => !taken[passenger.id]);
      if (next) setActivePassenger(next.id);
    }
  }

  function finish(clearSeats: boolean) {
    updateDraft((current) => ({ ...current, seats: clearSeats ? {} : current.seats, seatsReviewed: true }));
    router.push(`/booking/${offerId}/review`);
  }

  const header = (
    // Nudged up and a size down from the standard page title.
    <div className="-mt-4 grid gap-1.5 sm:-mt-6">
      <h1 className="font-sporting text-[26px] leading-[1.05] font-bold tracking-[-0.03em] sm:text-[32px] text-balance">Choose seats</h1>
      <p className="text-slate">Optional. Skip this and the airline assigns seats at check-in.</p>
    </div>
  );

  if (load.status === "loading") {
    return (
      <div className="grid gap-6">
        {header}
        <div className={`${panel} grid place-items-center px-6 py-16`}>
          <Spinner label="Loading the cabin layout…" />
        </div>
      </div>
    );
  }

  if (load.status === "error" || !load.data.seat_maps.length) {
    return (
      <div className="grid gap-6">
        {header}
        {load.status === "error" ? (
          <Notice tone="error" title="Seat maps didn't load">
            {load.message} You can still book; the airline will assign seats.
          </Notice>
        ) : (
          <Notice title="Seat selection isn't offered for this flight">
            {offer.airline.name} assigns seats at check-in for this fare.
          </Notice>
        )}
        <form id={SEAT_FORM_ID} hidden onSubmit={(event) => { event.preventDefault(); finish(true); }} />
      </div>
    );
  }

  const mapsBySegment = Object.fromEntries(load.data.seat_maps.map((map) => [map.segment_id, map]));
  const seatMap = mapsBySegment[segmentId];
  const selections = draft.seats[segmentId] ?? {};

  return (
    <div className="grid gap-6">
      {header}

      {segments.length > 1 && (
        <div role="tablist" aria-label="Flights" className="flex flex-wrap gap-2">
          {segments.map((segment) => {
            const picked = Object.keys(draft.seats[segment.id] ?? {}).length;
            return (
              <button
                key={segment.id}
                role="tab"
                type="button"
                aria-selected={segment.id === segmentId}
                onClick={() => setSegmentId(segment.id)}
                className={`${btnBase} rounded-xl px-4 py-2.5 ${segment.id === segmentId ? btnPrimary : btnSecondary}`}
              >
                {airportCode(segment.origin)} to {airportCode(segment.destination)}
                <span className="text-xs font-medium opacity-75">
                  {mapsBySegment[segment.id] ? `${picked}/${passengers.length}` : "no map"}
                </span>
              </button>
            );
          })}
        </div>
      )}

      <div className="grid gap-6 md:grid-cols-[220px_minmax(0,1fr)]">
        <fieldset className="grid content-start gap-2">
          <legend className="mb-2 text-sm font-semibold">Choosing for</legend>
          {passengers.map((passenger) => {
            const seat = selections[passenger.id];
            return (
              <label
                key={passenger.id}
                className={`flex cursor-pointer items-center justify-between gap-3 rounded-xl border px-3.5 py-3 text-sm has-focus-visible:outline-2 has-focus-visible:outline-brown ${
                  activePassenger === passenger.id ? "border-brown bg-ok-soft" : "border-line bg-paper hover:bg-mist"
                }`}
              >
                <input
                  type="radio"
                  name="seat-passenger"
                  className="sr-only"
                  checked={activePassenger === passenger.id}
                  onChange={() => setActivePassenger(passenger.id)}
                />
                <span className="truncate font-semibold">{passenger.label}</span>
                <span className="shrink-0 text-xs text-slate">
                  {seat ? <span className="font-bold text-brown">{seat.designator}</span> : "No seat"}
                </span>
              </label>
            );
          })}
          {selections[activePassenger] && (
            <button type="button" className={`${textLink} mt-1 cursor-pointer justify-self-start`} onClick={() => select(activePassenger, null)}>
              Remove {selections[activePassenger].designator}
            </button>
          )}
        </fieldset>

        <div className={`${panel} min-w-0 py-6`}>
          {seatMap ? (
            <SeatMap
              seatMap={seatMap}
              passengers={passengers}
              activePassengerId={activePassenger}
              selections={selections}
              onSelect={select}
            />
          ) : (
            <p className="px-6 text-sm text-slate">The airline doesn&apos;t offer seat selection on this flight.</p>
          )}
        </div>
      </div>

      {/* Submitted by "Continue to review" in the trip summary. Unpicked travellers get a seat at check-in. */}
      <form id={SEAT_FORM_ID} hidden onSubmit={(event) => { event.preventDefault(); finish(false); }} />
    </div>
  );
}

export default function SeatStep({ offerId }: { offerId: string }) {
  const [draft] = useBookingDraft(offerId);
  return (
    <StepGate draft={draft} offerId={offerId} needsPassengers>
      {(ready) => <SeatPicker draft={ready} offerId={offerId} />}
    </StepGate>
  );
}
