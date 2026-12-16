import { textLink } from "@/lib/styles";
import type { Metadata } from "next";
import Link from "next/link";

import Navbar from "@/components/layout/navbar";
import OrderError from "@/components/trips/order-error";
import OrderSummary from "@/components/trips/order-summary";
import Ticket from "@/components/trips/ticket";
import { backend } from "@/lib/api/server";
import type { OrderResponse } from "@/lib/types";

export const metadata: Metadata = { title: "Voyage | Booking confirmed" };

export default async function ConfirmationPage({ params }: PageProps<"/booking/confirmation/[orderId]">) {
  const { orderId } = await params;
  let order: OrderResponse | null = null;
  let failure: unknown = null;
  try {
    order = await backend<OrderResponse>(`/orders/${encodeURIComponent(orderId)}`);
  } catch (error) {
    failure = error;
  }

  return (
    <>
      <Navbar transparent />
      {/* Manrope for the heading and buttons; the ticket and summary rows use the serif face */}
      <main className="mx-auto grid w-full max-w-7xl flex-1 content-start gap-8 px-[5%] py-10 font-nav sm:py-14 xl:px-0">
        {order ? (
          <>
            <h1 className="-mt-4 font-sporting text-[26px] leading-[1.05] font-bold tracking-[-0.07em] sm:-mt-6 sm:text-[32px] text-balance">
              Ticket booked
            </h1>
            <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
              <Ticket order={order} />
              {/* The summary with the next steps stacked under it */}
              <div className="grid gap-3">
                <OrderSummary order={order} />
                <Link
                  href={`/trips/${order.id}`}
                  className="inline-flex h-12 items-center justify-center rounded-md bg-brown px-8 text-[15px] font-semibold text-cream transition-colors hover:bg-brown-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
                >
                  Manage this trip
                </Link>
                <Link
                  href="/flights"
                  className="inline-flex h-12 items-center justify-center rounded-md border border-brown/70 bg-[#fcf8f5]/60 px-8 text-[15px] font-semibold text-ink backdrop-blur-sm transition-colors hover:bg-[#fcf8f5] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
                >
                  Book another flight
                </Link>
                <Link href={`/tickets/processing/${order.id}`} className={`${textLink} justify-self-center py-2`}>
                  Check ticket status
                </Link>
              </div>
            </div>
          </>
        ) : (
          <OrderError error={failure} path={`/booking/confirmation/${orderId}`} />
        )}
      </main>
    </>
  );
}
