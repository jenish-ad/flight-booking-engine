import type { Metadata } from "next";
import { Suspense } from "react";

import OfferList from "@/components/flights/offer-list";
import FlightSearchForm, { type TripType } from "@/components/flights/flight-search-form";
import Navbar from "@/components/layout/navbar";
import PhotoBackdrop from "@/components/layout/photo-backdrop";
import EmptyState from "@/components/ui/empty-state";
import Notice from "@/components/ui/notice";
import Spinner from "@/components/ui/spinner";
import { ApiError } from "@/lib/api/errors";
import { backend } from "@/lib/api/server";
import { CABIN_LABELS, cabinLabel, calendarDate } from "@/lib/format";
import type { CabinClass, FlightSearchRequest, FlightSearchResponse } from "@/lib/types";

export const metadata: Metadata = { title: "Voyage | Flight results" };

const one = (value: string | string[] | undefined) => (Array.isArray(value) ? value[0] : value) ?? "";
const all = (value: string | string[] | undefined) => (Array.isArray(value) ? value : value ? [value] : []);
const DATE = /^\d{4}-\d{2}-\d{2}$/;

function parseSearch(params: Record<string, string | string[] | undefined>) {
  const origin = one(params.from).trim().toUpperCase();
  const destination = one(params.to).trim().toUpperCase();
  const departure_date = one(params.departure);
  // Links without a trip type are one way unless they carry a return date.
  const trip: TripType = one(params.trip) === "round" || (!one(params.trip) && one(params.return)) ? "round" : "oneway";
  const return_date = trip === "round" ? one(params.return) : "";
  const adults = Math.min(9, Math.max(1, Number.parseInt(one(params.adults) || one(params.travelers) || "1", 10) || 1));
  // One child_age per child; anything outside 2–17 is dropped rather than guessed.
  const child_ages = all(params.child_age)
    .map((age) => Number.parseInt(age, 10))
    .filter((age) => age >= 2 && age <= 17)
    .slice(0, 8);
  const cabin = one(params.cabin) as CabinClass;
  const cabin_class: CabinClass = cabin in CABIN_LABELS ? cabin : "economy";

  const problems: string[] = [];
  if (!/^[A-Z]{3}$/.test(origin)) problems.push("Choose where you're flying from.");
  if (!/^[A-Z]{3}$/.test(destination)) problems.push("Choose where you're flying to.");
  if (origin && origin === destination) problems.push("Origin and destination must be different airports.");
  if (!DATE.test(departure_date)) problems.push("Pick a departure date.");
  if (trip === "round") {
    if (!DATE.test(return_date)) problems.push("Pick a return date, or choose One way.");
    else if (DATE.test(departure_date) && return_date < departure_date) problems.push("The return date can't be before the departure date.");
  }
  if (adults + child_ages.length > 9) problems.push("At most 9 people can travel on one booking.");

  const request: FlightSearchRequest = {
    origin,
    destination,
    departure_date,
    ...(trip === "round" && { return_date }),
    adults,
    ...(child_ages.length > 0 && { child_ages }),
    cabin_class,
  };
  return { request, trip, problems };
}

async function Results({ request }: { request: FlightSearchRequest }) {
  let result: FlightSearchResponse;
  try {
    result = await backend<FlightSearchResponse>("/flights/search", { method: "POST", json: request, auth: false });
  } catch (error) {
    const message = error instanceof ApiError ? error.message : "Search failed.";
    return <Notice tone="error" title="We couldn't search flights">{message}</Notice>;
  }

  if (!result.offers.length) {
    return (
      <EmptyState title={request.return_date ? "No flights for these dates" : "No flights on this date"}>
        Airlines aren&apos;t selling seats for {request.origin} to {request.destination} on {calendarDate(request.departure_date)}
        {request.return_date && `, returning ${calendarDate(request.return_date)}`}
        {request.cabin_class !== "economy" && ` in ${cabinLabel(request.cabin_class).toLowerCase()}`}. Try other dates,
        a nearby airport or a different cabin.
      </EmptyState>
    );
  }
  return <OfferList offers={result.offers} />;
}

export default async function FlightsPage({ searchParams }: PageProps<"/flights">) {
  const params = await searchParams;
  const { request, trip, problems } = parseSearch(params);
  const defaults = {
    // A fresh visit (no search yet) starts on Round trip.
    trip: Object.keys(params).length ? trip : ("round" as const),
    from: request.origin,
    to: request.destination,
    departure: request.departure_date,
    returnDate: request.return_date,
    adults: request.adults,
    childAges: request.child_ages,
    cabin: request.cabin_class,
  };

  return (
    <PhotoBackdrop>
      <Navbar transparent />
      <main className="mx-auto grid w-full max-w-400 flex-1 content-start gap-10 px-[5%] pt-6 pb-16 lg:px-[3.2%] lg:pt-8">
        <h1 className="sr-only">
          {request.origin && request.destination ? `Flights from ${request.origin} to ${request.destination}` : "Search flights"}
        </h1>

        <FlightSearchForm defaults={defaults} />

        {problems.length ? null : (
          <Suspense
            key={JSON.stringify(request)}
            fallback={
              <div className="grid place-items-center border border-[#e5ddd6] bg-[#fbf8f6] px-6 py-16">
                <Spinner label="Asking airlines for prices…" />
              </div>
            }
          >
            <Results request={request} />
          </Suspense>
        )}
      </main>
    </PhotoBackdrop>
  );
}
