// MOCK DATA: no backend until payments/tickets/admin are implemented

export type TicketStatus = "processing" | "ready" | "failed" | "cancelled";

export interface MockTicket {
  bookingId: string;
  bookingReference: string;
  origin: string;
  destination: string;
  departingAt: string;
  passengers: string[];
  status: TicketStatus;
  updatedAt: string;
}

export const ticketStatuses: TicketStatus[] = ["processing", "ready", "failed", "cancelled"];

// The steps a ticket goes through, in order. "failed" and "cancelled" stop the line.
export const ticketSteps = [
  { label: "Booking confirmed", detail: "The airline has your seats." },
  { label: "Payment checked", detail: "We match the payment to your booking." },
  { label: "Ticket issued", detail: "Your e-ticket is ready to download." },
];

export const stepsDone: Record<TicketStatus, number> = {
  processing: 1,
  ready: 3,
  failed: 1,
  cancelled: 0,
};

export const supportContact = {
  email: "support@voyage.example",
  phone: "+977 1 400 0000",
  hours: "Every day, 08:00–20:00 (Nepal time)",
};

export const mockTickets: MockTicket[] = [
  {
    bookingId: "ord_mock_ready_01",
    bookingReference: "KTM4DL",
    origin: "KTM",
    destination: "DEL",
    departingAt: "2027-01-14T09:35:00",
    passengers: ["Asha Shrestha"],
    status: "ready",
    updatedAt: "2026-12-10T08:12:00Z",
  },
  {
    bookingId: "ord_mock_processing_02",
    bookingReference: "PKR7BK",
    origin: "KTM",
    destination: "BKK",
    departingAt: "2027-02-02T13:10:00",
    passengers: ["Ram Thapa", "Sita Thapa"],
    status: "processing",
    updatedAt: "2026-12-12T16:40:00Z",
  },
  {
    bookingId: "ord_mock_failed_03",
    bookingReference: "DXB2QF",
    origin: "KTM",
    destination: "DXB",
    departingAt: "2027-01-28T22:05:00",
    passengers: ["Bikash Gurung"],
    status: "failed",
    updatedAt: "2026-12-11T11:02:00Z",
  },
  {
    bookingId: "ord_mock_cancelled_04",
    bookingReference: "SIN9MX",
    origin: "KTM",
    destination: "SIN",
    departingAt: "2026-12-30T07:45:00",
    passengers: ["Nima Sherpa"],
    status: "cancelled",
    updatedAt: "2026-12-05T09:30:00Z",
  },
];

// Any booking id resolves: a known mock, or a new booking that is still processing.
export function mockTicketFor(bookingId: string): MockTicket {
  return (
    mockTickets.find((ticket) => ticket.bookingId === bookingId) ?? {
      ...mockTickets[1],
      bookingId,
      bookingReference: "—",
      status: "processing",
    }
  );
}
