"use client";

import Form from "next/form";
import { useState, type ReactNode } from "react";

import { CABIN_LABELS } from "@/lib/format";

import AirportField, { airportValue } from "./airport-field";
import DateField from "./date-fields";

export type TripType = "round" | "oneway";

export interface SearchDefaults {
  trip?: TripType;
  from?: string;
  to?: string;
  departure?: string;
  returnDate?: string;
  adults?: number;
  childAges?: number[];
  cabin?: string;
}

// Duffel prices at most nine passengers per search.
const MAX_PASSENGERS = 9;
const CHILD_AGES = Array.from({ length: 16 }, (_, index) => index + 2);
const range = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, index) => from + index);

// Submits as a client-side navigation to /flights?trip=…&from=…&to=… (next/form),
// so only the results re-render. Top row: trip type and the cabin/passenger
// pickers. Main row: route, dates and the search button. When children are
// chosen, a third row asks each child's age (Duffel prices children by age).
export default function FlightSearchForm({ defaults = {} }: { defaults?: SearchDefaults }) {
  const [trip, setTrip] = useState<TripType>(defaults.trip ?? "round");
  const [from, setFrom] = useState(() => airportValue(defaults.from));
  const [to, setTo] = useState(() => airportValue(defaults.to));
  const [departure, setDeparture] = useState(defaults.departure ?? "");
  const [returnDate, setReturnDate] = useState(defaults.returnDate ?? "");
  const [adults, setAdults] = useState(defaults.adults ?? 1);
  const [childAges, setChildAges] = useState<number[]>(defaults.childAges ?? []);

  function changeDeparture(value: string) {
    setDeparture(value);
    if (returnDate && value && returnDate < value) setReturnDate("");
  }

  function changeChildren(count: number) {
    setChildAges((ages) => (count > ages.length ? [...ages, ...Array(count - ages.length).fill(8)] : ages.slice(0, count)));
  }

  return (
    <Form action="/flights" className="grid rounded-lg border border-[#e6d9cf] bg-[#fcf8f5]/90 shadow-[0_10px_30px_-22px_#5a2d1640]">
      <div className="flex flex-wrap items-center justify-between gap-x-6 gap-y-3 border-b border-[#ece1d8] px-5 py-3 sm:px-6">
        <fieldset className="flex items-center gap-7">
          <legend className="sr-only">Trip type</legend>
          <TripRadio value="round" checked={trip === "round"} onChange={setTrip}>
            Round trip
          </TripRadio>
          <TripRadio value="oneway" checked={trip === "oneway"} onChange={setTrip}>
            One way
          </TripRadio>
        </fieldset>

        <div className="flex flex-wrap items-center gap-y-2 divide-x divide-[#e6d9cf]">
          <Picker name="cabin" label="Cabin" value={defaults.cabin ?? "economy"} options={Object.entries(CABIN_LABELS)} />
          <Picker
            name="adults"
            label="Adults"
            icon={<PersonIcon />}
            value={String(adults)}
            onChange={(value) => setAdults(Number(value))}
            options={range(1, MAX_PASSENGERS - childAges.length).map((count) => [String(count), `${count} ${count === 1 ? "adult" : "adults"}`])}
          />
          <Picker
            label="Children"
            icon={<PersonIcon />}
            value={String(childAges.length)}
            onChange={(value) => changeChildren(Number(value))}
            options={range(0, MAX_PASSENGERS - adults).map((count) => [String(count), `${count} ${count === 1 ? "child" : "children"}`])}
          />
        </div>
      </div>

      <div className="grid gap-1 p-2 md:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)_minmax(0,0.85fr)_minmax(0,0.85fr)_auto] md:items-center">
        <AirportField label="From" name="from" value={from} onValueChange={setFrom} />

        <button
          type="button"
          aria-label="Swap origin and destination"
          onClick={() => {
            setFrom(to);
            setTo(from);
          }}
          className="mx-auto grid size-10 cursor-pointer place-items-center rounded-full bg-white text-ink shadow-[0_2px_10px_-2px_#5a2d1633] transition duration-200 hover:scale-105 active:scale-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none max-md:rotate-90"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" className="size-4.5" aria-hidden="true">
            <path d="M16 3l4 4-4 4M20 7H8M8 21l-4-4 4-4M4 17h12" />
          </svg>
        </button>

        <AirportField label="To" name="to" value={to} onValueChange={setTo} />

        <div className="md:border-l md:border-[#e6d9cf]">
          <DateField label="Depart" name="departure" icon={<CalendarIcon />} value={departure} onChange={changeDeparture} />
        </div>
        <div className="md:border-l md:border-[#e6d9cf]">
          <DateField
            label="Return"
            name="return"
            icon={<CalendarIcon />}
            value={returnDate}
            onChange={setReturnDate}
            min={departure || undefined}
            disabled={trip === "oneway"}
            onDisabledClick={() => setTrip("round")}
          />
        </div>

        <button
          type="submit"
          className="flex h-14 cursor-pointer items-center justify-center gap-2.5 rounded-md bg-brown px-5 text-[15px] font-semibold text-cream transition-colors duration-200 hover:bg-brown-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown md:h-15 md:w-17 md:px-0 motion-reduce:transition-none"
        >
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" className="size-6" aria-hidden="true">
            <circle cx="11" cy="11" r="7" />
            <path d="m20 20-3.5-3.5" />
          </svg>
          <span className="md:sr-only">Search flights</span>
        </button>
      </div>

      {childAges.length > 0 && (
        <fieldset className="flex flex-wrap items-center gap-x-6 gap-y-2 border-t border-[#ece1d8] px-5 py-3 sm:px-6">
          <legend className="sr-only">Children&apos;s ages</legend>
          <span className="text-[13px] text-slate">Age on the day of travel</span>
          {childAges.map((age, index) => (
            <Picker
              key={index}
              name="child_age"
              label={`Child ${index + 1}`}
              showLabel
              value={String(age)}
              onChange={(value) => setChildAges((ages) => ages.map((current, i) => (i === index ? Number(value) : current)))}
              options={CHILD_AGES.map((years) => [String(years), `${years} years`])}
            />
          ))}
        </fieldset>
      )}
    </Form>
  );
}

function TripRadio({ value, checked, onChange, children }: { value: TripType; checked: boolean; onChange: (value: TripType) => void; children: ReactNode }) {
  return (
    <label className="flex cursor-pointer items-center gap-2.5 text-[14px] font-medium text-ink">
      <input
        type="radio"
        name="trip"
        value={value}
        checked={checked}
        onChange={() => onChange(value)}
        className="size-4.5 shrink-0 cursor-pointer appearance-none rounded-full border border-[#c9bcb1] bg-white transition-colors checked:border-brown checked:bg-brown focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
      />
      {children}
    </label>
  );
}

// A compact select with an optional icon and a small chevron. `value` without
// `onChange` leaves it uncontrolled, starting at that value.
function Picker({
  name,
  label,
  showLabel = false,
  icon,
  value,
  onChange,
  options,
}: {
  name?: string;
  label: string;
  showLabel?: boolean;
  icon?: ReactNode;
  value: string;
  onChange?: (value: string) => void;
  options: [string, string][];
}) {
  return (
    <label className="flex cursor-pointer items-center gap-2.5 px-5 text-[14px] font-medium text-ink first:pl-0 last:pr-0">
      {icon}
      <span className={showLabel ? "text-[13px] font-normal text-slate" : "sr-only"}>{label}</span>
      <span className="relative flex items-center">
        <select
          name={name}
          className="cursor-pointer appearance-none bg-transparent py-1 pr-6 outline-none focus-visible:rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown"
          {...(onChange ? { value, onChange: (event: React.ChangeEvent<HTMLSelectElement>) => onChange(event.target.value) } : { defaultValue: value })}
        >
          {options.map(([optionValue, optionLabel]) => (
            <option key={optionValue} value={optionValue} className={optionClass}>
              {optionLabel}
            </option>
          ))}
        </select>
        <svg viewBox="0 0 12 12" className="pointer-events-none absolute right-0 size-3" aria-hidden="true">
          <path d="m2.5 4.5 3.5 3.5 3.5-3.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </span>
    </label>
  );
}

const iconClass = "size-5.5 shrink-0 text-ink";

// Dropdown rows, in browsers with customizable selects: the checked one in brown.
const optionClass =
  "supports-[appearance:base-select]:cursor-pointer supports-[appearance:base-select]:rounded supports-[appearance:base-select]:px-3 supports-[appearance:base-select]:py-2.5 supports-[appearance:base-select]:text-sm supports-[appearance:base-select]:font-medium supports-[appearance:base-select]:text-ink supports-[appearance:base-select]:hover:not-checked:bg-[#f3eeea] supports-[appearance:base-select]:focus-visible:not-checked:bg-[#f3eeea] supports-[appearance:base-select]:focus-visible:outline-none supports-[appearance:base-select]:checked:bg-brown supports-[appearance:base-select]:checked:font-semibold supports-[appearance:base-select]:checked:text-cream";



function CalendarIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" className={iconClass} aria-hidden="true">
      <rect x="3.5" y="5" width="17" height="15.5" rx="2" />
      <path d="M3.5 9.5h17M8 3v4M16 3v4" />
    </svg>
  );
}

function PersonIcon() {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" className="size-4.5 shrink-0" aria-hidden="true">
      <circle cx="12" cy="8" r="3.75" />
      <path d="M4.75 20c.8-3.6 3.7-5.5 7.25-5.5s6.45 1.9 7.25 5.5" />
    </svg>
  );
}
