// MOCK DATA: no backend until payments/tickets/admin are implemented
import { pageTitle, textLink } from "@/lib/styles";
import type { Metadata } from "next";
import Link from "next/link";

import TicketStatus from "@/components/tickets/ticket-status";
import { mockTicketFor } from "@/data/mockTickets";

export const metadata: Metadata = { title: "Voyage | Ticket status" };

export default async function TicketProcessingPage({ params }: PageProps<"/tickets/processing/[bookingId]">) {
  const { bookingId } = await params;
  const ticket = mockTicketFor(bookingId);

  return (
    <>
      <div className="flex flex-wrap items-end justify-between gap-4">
        <h1 className={pageTitle}>Ticket status</h1>
        <Link href="/tickets" className={textLink}>
          All tickets
        </Link>
      </div>
      <TicketStatus ticket={ticket} />
    </>
  );
}
