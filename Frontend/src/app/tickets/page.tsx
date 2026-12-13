// MOCK DATA: no backend until payments/tickets/admin are implemented
import { btn, btnPrimary, pageTitle, panel } from "@/lib/styles";
import type { Metadata } from "next";
import Link from "next/link";

import EmptyState from "@/components/ui/empty-state";
import StatusBadge from "@/components/ui/status-badge";
import { mockTickets, ticketStatuses, type TicketStatus } from "@/data/mockTickets";
import { calendarDate } from "@/lib/format";

export const metadata: Metadata = { title: "Voyage | My tickets" };

const filterBase = "rounded-full border px-3.5 py-1.5 text-[13px] font-semibold capitalize transition-colors motion-reduce:transition-none";

export default async function TicketsPage({ searchParams }: PageProps<"/tickets">) {
  const raw = (await searchParams).status;
  const status = ticketStatuses.find((value) => value === raw) as TicketStatus | undefined;
  const tickets = status ? mockTickets.filter((ticket) => ticket.status === status) : mockTickets;
  const counts = ticketStatuses.map((value) => ({
    status: value,
    count: mockTickets.filter((ticket) => ticket.status === value).length,
  }));

  return (
    <>
      <h1 className={pageTitle}>My tickets</h1>

      <dl className="grid grid-cols-2 gap-px overflow-hidden rounded-2xl border border-line bg-line lg:grid-cols-4">
        {counts.map(({ status: value, count }) => (
          <div key={value} className="bg-paper p-5">
            <dt className="text-sm text-slate capitalize">{value}</dt>
            <dd className="font-serif text-4xl tabular-nums">{count}</dd>
          </div>
        ))}
      </dl>

      <nav aria-label="Filter tickets by status" className="flex flex-wrap gap-2">
        {[undefined, ...ticketStatuses].map((value) => {
          const active = value === status;
          return (
            <Link
              key={value ?? "all"}
              href={value ? `/tickets?status=${value}` : "/tickets"}
              aria-current={active ? "page" : undefined}
              className={`${filterBase} ${active ? "border-brown bg-brown text-cream" : "border-line bg-paper text-brown hover:bg-mist"}`}
            >
              {value ?? "All"}
            </Link>
          );
        })}
      </nav>

      {tickets.length === 0 ? (
        <EmptyState
          title={status ? `No ${status} tickets` : "No tickets yet"}
          action={
            <Link href="/flights" className={`${btn} ${btnPrimary}`}>
              Search flights
            </Link>
          }
        >
          Tickets for the flights you book appear here.
        </EmptyState>
      ) : (
        <ul className="grid gap-3">
          {tickets.map((ticket) => (
            <li key={ticket.bookingId}>
              <Link
                href={`/tickets/processing/${ticket.bookingId}`}
                className={`${panel} grid grid-cols-[1fr_auto] items-center gap-4 p-5 transition-colors hover:bg-mist motion-reduce:transition-none sm:grid-cols-[1fr_auto_auto] sm:gap-8`}
              >
                <div>
                  <p className="font-serif text-2xl tracking-[0.06em]">
                    {ticket.origin} → {ticket.destination}
                  </p>
                  <p className="text-sm text-slate">
                    {calendarDate(ticket.departingAt.slice(0, 10))} · Ref {ticket.bookingReference} · {ticket.passengers.join(", ")}
                  </p>
                </div>
                <p className="hidden text-sm text-slate sm:block">
                  {ticket.passengers.length} {ticket.passengers.length === 1 ? "traveller" : "travellers"}
                </p>
                <StatusBadge status={ticket.status} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
