"use client";

import { useMemo, useState, type ReactNode } from "react";

import { sliceMinutes } from "@/lib/format";
import type { FlightOffer } from "@/lib/types";

import OfferCard from "./offer-card";

type Stops = "any" | "0" | "1";
type Sort = "cheapest" | "priciest" | "fastest";

const stopOptions: { value: Stops; label: string }[] = [
  { value: "any", label: "Any number of stops" },
  { value: "0", label: "Non-stop" },
  { value: "1", label: "1 stop" },
];

const price = (offer: FlightOffer) => Number(offer.total_amount);
// Time in the air plus layovers, over every slice of the trip.
const travelMinutes = (offer: FlightOffer) => offer.slices.reduce((total, slice) => total + (sliceMinutes(slice) ?? 0), 0);

const sortOptions: { value: Sort; label: string; compare: (a: FlightOffer, b: FlightOffer) => number }[] = [
  { value: "cheapest", label: "Cheapest", compare: (a, b) => price(a) - price(b) },
  { value: "priciest", label: "Most expensive", compare: (a, b) => price(b) - price(a) },
  { value: "fastest", label: "Fastest", compare: (a, b) => travelMinutes(a) - travelMinutes(b) || price(a) - price(b) },
];

// "1 stop" means at most one stop on each slice, so a round trip can't hide a two-stop leg.
const maxStops = (offer: FlightOffer) => Math.max(...offer.slices.map((slice) => slice.stops));

// Results with a filter sidebar.
export default function OfferList({ offers }: { offers: FlightOffer[] }) {
  const [stops, setStops] = useState<Stops>("any");
  const [sort, setSort] = useState<Sort>("cheapest");

  const visible = useMemo(() => {
    const compare = sortOptions.find((option) => option.value === sort)!.compare;
    return offers.filter((offer) => stops === "any" || maxStops(offer) === Number(stops)).sort(compare);
  }, [offers, stops, sort]);

  const reset = () => {
    setStops("any");
    setSort("cheapest");
  };

  return (
    <div className="grid items-start gap-5 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="grid rounded-md border border-[#efe1d8] bg-[#fbf1ec] px-5 pt-4 pb-2 shadow-[0_1px_2px_#6b3d1e0d]">
        <div className="flex items-center justify-between border-b border-[#e6d6cc] pb-3.5">
          <h2 className="font-sporting text-[22px] font-bold text-balance">Filters</h2>
          <button
            type="button"
            onClick={reset}
            className="flex cursor-pointer items-center gap-1.5 rounded-sm text-[14px] font-medium text-brown transition-colors hover:text-brown-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown"
          >
            <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M20 11a8 8 0 1 0-2.3 5.7" />
              <path d="M20 4v7h-7" />
            </svg>
            Reset
          </button>
        </div>

        <FilterGroup title="Stops">
          {stopOptions.map((option) => (
            <Radio key={option.value} name="stops" checked={stops === option.value} onChange={() => setStops(option.value)}>
              {option.label}
            </Radio>
          ))}
        </FilterGroup>

        <FilterGroup title="Sort by">
          {sortOptions.map((option) => (
            <Radio key={option.value} name="sort" checked={sort === option.value} onChange={() => setSort(option.value)}>
              {option.label}
            </Radio>
          ))}
        </FilterGroup>
      </aside>

      <section className="grid gap-3" aria-label="Flights">
        <p className="text-[14px] text-[#6f625a]" aria-live="polite">
          {visible.length} {visible.length === 1 ? "flight" : "flights"} found
        </p>
        {visible.length ? (
          <ul className="grid gap-3">
            {visible.map((offer) => (
              <OfferCard key={offer.id} offer={offer} />
            ))}
          </ul>
        ) : (
          <p className="rounded-md border border-[#efe1d8] bg-[#fbf1ec] px-6 py-8 text-[15px] text-[#6f625a]">
            No flights match these filters.{" "}
            <button type="button" className="cursor-pointer font-medium text-brown underline underline-offset-4" onClick={reset}>
              Reset filters
            </button>
          </p>
        )}
      </section>
    </div>
  );
}

// A collapsible section of the sidebar, open by default.
function FilterGroup({ title, children }: { title: string; children: ReactNode }) {
  return (
    <details open className="group/filter border-[#e6d6cc] py-3 [&+&]:border-t">
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 rounded-sm py-1 text-[16px] font-semibold focus-visible:outline-2 focus-visible:outline-brown [&::-webkit-details-marker]:hidden">
        {title}
        <svg viewBox="0 0 12 12" className="size-3 rotate-180 transition-transform duration-200 group-open/filter:rotate-0 motion-reduce:transition-none" aria-hidden="true">
          <path d="m2 8 4-4 4 4" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </summary>
      <fieldset className="grid gap-1.5 pt-2.5">
        <legend className="sr-only">{title}</legend>
        {children}
      </fieldset>
    </details>
  );
}

function Radio({ name, checked, onChange, children }: { name: string; checked: boolean; onChange: () => void; children: ReactNode }) {
  return (
    <label className="flex cursor-pointer items-center gap-3 py-1 text-[14px]">
      <input
        type="radio"
        name={name}
        checked={checked}
        onChange={onChange}
        className="size-5 shrink-0 cursor-pointer appearance-none rounded-full border border-[#d9c6ba] bg-white transition-colors checked:border-brown checked:bg-brown hover:border-brown/60 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
      />
      {children}
    </label>
  );
}
