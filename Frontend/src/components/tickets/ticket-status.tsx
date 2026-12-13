// MOCK DATA: no backend until payments/tickets/admin are implemented
"use client";
import { btn, btnPrimary, btnSecondary, panel } from "@/lib/styles";

import { useState } from "react";

import Notice from "@/components/ui/notice";
import StatusBadge from "@/components/ui/status-badge";
import { stepsDone, supportContact, ticketSteps, type MockTicket } from "@/data/mockTickets";
import { calendarDate } from "@/lib/format";

const headline: Record<MockTicket["status"], string> = {
  processing: "We're issuing your ticket",
  ready: "Your ticket is ready",
  failed: "We couldn't issue your ticket",
  cancelled: "This booking was cancelled",
};

export default function TicketStatus({ ticket }: { ticket: MockTicket }) {
  const [downloadNote, setDownloadNote] = useState(false);
  const done = stepsDone[ticket.status];
  const stopped = ticket.status === "failed" || ticket.status === "cancelled";

  return (
    <section className={`${panel} grid gap-6 p-5 sm:p-7`}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="grid gap-1">
          <h2 className="font-sporting text-2xl text-balance">{headline[ticket.status]}</h2>
          <p className="text-sm text-slate">
            {ticket.origin} → {ticket.destination} · {calendarDate(ticket.departingAt.slice(0, 10))} · Ref {ticket.bookingReference}
          </p>
        </div>
        <StatusBadge status={ticket.status} />
      </div>

      <ol className="grid gap-4 sm:grid-cols-3">
        {ticketSteps.map((step, index) => {
          const complete = index < done;
          const current = !stopped && index === done;
          return (
            <li key={step.label} className="grid grid-cols-[auto_1fr] items-start gap-3" aria-current={current ? "step" : undefined}>
              <span
                className={`grid size-7 place-content-center rounded-full border text-xs font-semibold ${
                  complete
                    ? "border-brown bg-brown text-cream"
                    : current
                      ? "border-brown text-brown"
                      : "border-line text-slate"
                }`}
                aria-hidden="true"
              >
                {complete ? "✓" : index + 1}
              </span>
              <span className="grid gap-0.5">
                <span className={`text-sm font-semibold ${complete || current ? "text-ink" : "text-slate"}`}>{step.label}</span>
                <span className="text-xs text-slate">{step.detail}</span>
              </span>
            </li>
          );
        })}
      </ol>

      {ticket.status === "processing" && (
        <Notice tone="info">This usually takes a few minutes. We&apos;ll email you when the ticket is ready.</Notice>
      )}

      {ticket.status === "ready" && (
        <div className="flex flex-wrap gap-3">
          {/* Mock: there is no ticket file to download yet. */}
          <button type="button" className={`${btn} ${btnPrimary}`} onClick={() => setDownloadNote(true)}>
            Download e-ticket
          </button>
          <button type="button" className={`${btn} ${btnSecondary}`} onClick={() => window.print()}>
            Print
          </button>
        </div>
      )}
      {downloadNote && <Notice tone="info">Ticket files aren&apos;t available yet: ticket upload is still being built.</Notice>}

      {ticket.status === "failed" && (
        <Notice tone="error" title="Contact support and we'll sort it out">
          {supportContact.email} · {supportContact.phone}
          {"\n"}
          {supportContact.hours}
        </Notice>
      )}

      {ticket.status === "cancelled" && (
        <Notice tone="warning">No ticket will be issued for this booking.</Notice>
      )}
    </section>
  );
}
