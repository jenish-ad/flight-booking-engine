"use client";

import Link from "next/link";
import { useState } from "react";

import { airportCode, dayShift, formatDuration, formatMoney, sliceMinutes, stopsLabel, travellersLabel, wallTime } from "@/lib/format";
import type { Airline, Airport, FlightOffer, FlightSlice } from "@/lib/types";

export function bookingHref(offer: FlightOffer) {
  // Pass along the displayed price so /price can check whether it has changed.
  const params = new URLSearchParams({ amount: offer.total_amount, currency: offer.total_currency });
  return `/booking/${offer.id}?${params}`;
}

// Colours that flip with the card when it turns brown on hover or keyboard focus.
const fade = "transition-colors duration-300 motion-reduce:transition-none";
const muted = `text-[#6f625a] group-hover:text-cream/80 group-focus-visible:text-cream/80 ${fade}`;
const divider = `bg-[#e6d6cc] group-hover:bg-cream/25 group-focus-visible:bg-cream/25 ${fade}`;

// A result in the list: the whole card links to booking.
export default function OfferCard({ offer }: { offer: FlightOffer }) {
  return (
    <li>
      <FlightCard offer={offer} href={bookingHref(offer)} />
    </li>
  );
}

// The flight as a card. With href it's a link that turns brown on hover;
// without one (the review page) it stays still.
export function FlightCard({ offer, href }: { offer: FlightOffer; href?: string }) {
  const travellers = offer.passengers.length;
  const firstSegment = offer.slices[0]?.segments[0];
  const flightNumber = firstSegment ? `${firstSegment.marketing_carrier.iata_code ?? ""}${firstSegment.flight_number}` : "";
  const layout = `grid gap-4 rounded-md border border-[#efe1d8] bg-[#fbf1ec] px-5 py-4 text-ink shadow-[0_1px_2px_#6b3d1e0d] sm:px-6 lg:grid-cols-[minmax(0,1fr)_1px_minmax(210px,0.42fr)_1px_minmax(130px,0.24fr)] lg:items-center lg:gap-0 lg:py-0 ${fade}`;

  const content = (
    <>
      <div className="grid gap-4 lg:py-4 lg:pr-7">
        {offer.slices.map((slice) => (
          <Route key={slice.id} slice={slice} />
        ))}
      </div>

      <span className={`hidden self-stretch lg:my-3.5 lg:block ${divider}`} aria-hidden="true" />

      <div className="flex items-center justify-between gap-4 lg:contents">
        <div className="flex min-w-0 items-center gap-3.5 lg:px-7">
          <AirlineLogo airline={offer.airline} />
          <div className="grid min-w-0 gap-1 text-[14px] leading-tight">
            <span className="font-medium">{offer.airline.name}</span>
            {flightNumber && <span className={muted}>{flightNumber}</span>}
          </div>
        </div>

        <span className={`hidden self-stretch lg:my-3.5 lg:block ${divider}`} aria-hidden="true" />

        <div className="grid shrink-0 justify-items-end lg:justify-items-center lg:px-5">
          <span className="text-[24px] leading-none font-semibold tabular-nums">{formatMoney(offer.total_amount, offer.total_currency)}</span>
          {travellers > 1 && <span className={`mt-1.5 text-xs ${muted}`}>for {travellersLabel(offer.passengers)}</span>}
        </div>
      </div>
    </>
  );

  // Only the link gets "group", so the hover colours never fire on the still card.
  return href ? (
    <Link
      href={href}
      className={`group ${layout} hover:border-brown hover:bg-brown hover:text-cream focus-visible:border-brown focus-visible:bg-brown focus-visible:text-cream focus-visible:outline-none`}
    >
      {content}
    </Link>
  ) : (
    <div className={layout}>{content}</div>
  );
}

function Route({ slice }: { slice: FlightSlice }) {
  const shift = dayShift(slice.departing_at, slice.arriving_at);
  const connections = slice.segments.slice(0, -1).map((segment) => airportCode(segment.destination));
  const line = `h-px flex-1 bg-[#d9c6ba] group-hover:bg-cream/45 group-focus-visible:bg-cream/45 ${fade}`;

  return (
    <div className="grid grid-cols-[minmax(0,auto)_minmax(0,1fr)_minmax(0,auto)] items-center gap-4 sm:gap-7">
      <Place label="From" airport={slice.origin} time={wallTime(slice.departing_at)} />

      <div className="grid justify-items-center gap-1.5 text-center">
        <span className="flex w-full items-center gap-2" aria-hidden="true">
          <span className={line} />
          <svg viewBox="0 0 24 24" className={`size-4 fill-brown group-hover:fill-cream group-focus-visible:fill-cream ${fade}`} aria-hidden="true">
            <path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z" transform="rotate(90 12 12)" />
          </svg>
          <span className={line} />
        </span>
        <span className="text-[13px]">{formatDuration(sliceMinutes(slice))}</span>
        {slice.stops > 0 && (
          <span className={`-mt-1 text-xs ${muted}`}>
            {stopsLabel(slice.stops)} via {connections.join(", ")}
          </span>
        )}
      </div>

      <Place label="To" airport={slice.destination} time={wallTime(slice.arriving_at)} shift={shift} end />
    </div>
  );
}

// "FROM · 18:30" over the airport code, with the city and country underneath.
function Place({ label, airport, time, shift = 0, end = false }: { label: string; airport: Airport; time: string; shift?: number; end?: boolean }) {
  return (
    <div className={`grid min-w-0 gap-1 ${end ? "justify-items-end text-right" : ""}`}>
      <span className={`text-[11px] font-medium tracking-[0.04em] uppercase tabular-nums ${muted}`}>
        {label} · {time}
        {shift > 0 && <sup className="ml-0.5 text-[9px] font-semibold">+{shift}</sup>}
      </span>
      <span className="text-[22px] leading-none font-semibold">{airportCode(airport)}</span>
      <span className={`max-w-40 truncate text-[12px] ${muted}`}>{placeName(airport)}</span>
    </div>
  );
}

// Short country names where the long official ones would crowd the card.
const SHORT_COUNTRIES: Record<string, string> = { US: "USA", GB: "UK", AE: "UAE" };
const countryNames = new Intl.DisplayNames(["en"], { type: "region" });

function placeName(airport: Airport) {
  const code = airport.iata_country_code?.toUpperCase();
  const country = code ? (SHORT_COUNTRIES[code] ?? countryNames.of(code) ?? code) : "";
  // Older cached results carry only the airport name.
  if (!airport.city_name) return airport.name;
  return country ? `${airport.city_name}, ${country}` : airport.city_name;
}

// The airline's logo from Duffel's public image CDN, on a circle that turns
// white with the card so the colours stay readable. Falls back to the airline
// code when there's no logo.
export function AirlineLogo({ airline }: { airline: Airline }) {
  const [failed, setFailed] = useState(false);
  const code = airline.iata_code;

  return (
    <span className={`grid size-11 shrink-0 place-items-center rounded-full group-hover:bg-white group-focus-visible:bg-white ${fade}`} aria-hidden="true">
      {code && !failed ? (
        // A small remote SVG: next/image would add nothing but config here.
        // eslint-disable-next-line @next/next/no-img-element
        <img
          src={`https://assets.duffel.com/img/airlines/for-light-background/full-color-logo/${code}.svg`}
          alt=""
          className="size-8 object-contain"
          loading="lazy"
          onError={() => setFailed(true)}
        />
      ) : (
        <span className="text-sm font-semibold text-ink">{code ?? airline.name.slice(0, 2).toUpperCase()}</span>
      )}
    </span>
  );
}
