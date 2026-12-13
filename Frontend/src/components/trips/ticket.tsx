import { box } from "@/lib/styles";
import SliceDetails from "@/components/flights/slice-details";
import StatusBadge from "@/components/ui/status-badge";
import { airportCode, formatDuration, sliceMinutes, wallDate, wallTime } from "@/lib/format";
import type { FlightSlice, OrderResponse } from "@/lib/types";

import TicketShell from "./ticket-shell";

const muted = "text-[#6f625a]";

// Bites half-circle notches out of the ticket with a mask (not painted
// circles), so the page photo shows through: one on the left edge level with
// the tear line (--tear-y, measured by TicketShell), and from 40rem, where the
// stub shows, one top and one bottom where the stub tears off.
const ticketCut =
  "[--notch:11px] [mask:radial-gradient(circle_var(--notch)_at_0_var(--tear-y,-99px),#0000_97%,#000)] min-[40rem]:[--stub:10.5rem] min-[40rem]:[mask:radial-gradient(circle_var(--notch)_at_0_var(--tear-y,-99px),#0000_97%,#000),radial-gradient(circle_var(--notch)_at_calc(100%-var(--stub))_0,#0000_97%,#000),radial-gradient(circle_var(--notch)_at_calc(100%-var(--stub))_100%,#0000_97%,#000)] min-[40rem]:mask-intersect";

// A paper boarding pass: route and itinerary on the left, a tear-off stub with
// the booking reference on the right (from sm up). Set in the serif face.
export default function Ticket({ order }: { order: OrderResponse }) {
  const roundTrip = order.slices.length > 1;

  return (
    <TicketShell className={`${ticketCut} ${box} grid font-serif text-ink sm:grid-cols-[minmax(0,1fr)_10.5rem]`}>
      <div className="grid min-w-0 gap-4 px-6 py-5 sm:px-8 sm:py-6">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="grid gap-0.5">
            <span className={`text-[13px] ${muted}`}>Booking reference</span>
            <span className="text-[28px] leading-none font-medium tracking-[0.02em]">{order.booking_reference}</span>
          </div>
          {order.cancelled_at && <StatusBadge status="cancelled" />}
        </div>

        {order.slices.map((slice, index) => (
          <Route key={slice.id} slice={slice} title={roundTrip ? (index === 0 ? "Outbound" : "Return") : undefined} />
        ))}

        {/* The tear line; the ticket's left notch is cut level with it */}
        <span data-tear className="-mr-2 block border-t-2 border-dotted border-[#cdbfb3] sm:-mr-8" aria-hidden="true" />

        <div className="grid gap-4 [&_p]:text-[14px]">
          {order.slices.map((slice) => (
            <SliceDetails key={slice.id} slice={slice} />
          ))}
        </div>
      </div>

      {/* The stub: dotted tear edge, the reference again and a decorative barcode */}
      <div className="hidden content-start justify-items-center gap-4 border-l-2 border-dotted border-[#cdbfb3] px-5 pt-8 pb-6 sm:grid">
        <div className="grid justify-items-center gap-1 text-center">
          <span className={`text-[11px] font-medium tracking-wider uppercase ${muted}`}>Booking ref</span>
          <span className="text-[22px] leading-none font-medium tracking-[0.02em]">{order.booking_reference}</span>
        </div>
        <Barcode value={order.booking_reference} />
      </div>
    </TicketShell>
  );
}

function Route({ slice, title }: { slice: FlightSlice; title?: string }) {
  const segment = slice.segments[0];
  const airline = segment ? `${segment.marketing_carrier.name} ${segment.marketing_carrier.iata_code ?? ""}${segment.flight_number}` : "";

  return (
    <div className="grid gap-2">
      {title && <span className={`text-[13px] ${muted}`}>{title}</span>}
      <div className="grid grid-cols-[minmax(0,auto)_minmax(2rem,1fr)_minmax(0,auto)] items-start gap-3">
        <Place code={airportCode(slice.origin)} name={slice.origin.name} when={slice.departing_at} />
        <span className="mt-5 flex items-center gap-2 sm:mt-6" aria-hidden="true">
          <span className="flex-1 border-t-2 border-dotted border-[#cdbfb3]" />
          <svg viewBox="0 0 24 24" className="size-6 shrink-0 fill-[#d9692b]">
            <path d="M21 16v-2l-8-5V3.5a1.5 1.5 0 0 0-3 0V9l-8 5v2l8-2.5V19l-2 1.5V22l3.5-1 3.5 1v-1.5L13 19v-5.5z" transform="rotate(90 12 12)" />
          </svg>
          <span className="flex-1 border-t-2 border-dotted border-[#cdbfb3]" />
        </span>
        <Place code={airportCode(slice.destination)} name={slice.destination.name} when={slice.arriving_at} end />
      </div>
      <p className="text-[15px]">
        {airline} · {formatDuration(sliceMinutes(slice))}
        {slice.stops > 0 && ` · ${slice.stops} ${slice.stops === 1 ? "stop" : "stops"}`}
      </p>
    </div>
  );
}

function Place({ code, name, when, end = false }: { code: string; name: string; when: string; end?: boolean }) {
  return (
    <div className={`grid min-w-0 gap-0.5 ${end ? "justify-items-end text-right" : ""}`}>
      <span className="text-[40px] leading-none font-medium sm:text-[46px]">{code}</span>
      <span className="text-[14px]">{name}</span>
      <span className="text-[16px] font-semibold tabular-nums">
        {wallDate(when)}, {wallTime(when)}
      </span>
    </div>
  );
}

// Decorative only: bar widths come from the reference's characters, so the
// same booking always draws the same barcode. It encodes nothing scannable.
function Barcode({ value }: { value: string }) {
  const bars: { y: number; h: number }[] = [];
  let y = 0;
  for (const char of `${value}${value}${value}`) {
    const code = char.charCodeAt(0);
    for (const width of [1 + (code % 3), 1 + ((code >> 2) % 3)]) {
      bars.push({ y, h: width * 1.5 });
      y += width * 1.5 + 2 + ((code >> 4) % 2) * 1.5;
    }
  }
  return (
    <svg viewBox={`0 0 48 ${y}`} className="h-40 w-12 fill-[#3a2a20]" preserveAspectRatio="none" aria-hidden="true">
      {bars.map((bar) => (
        <rect key={bar.y} x="0" y={bar.y} width="48" height={bar.h} />
      ))}
    </svg>
  );
}
