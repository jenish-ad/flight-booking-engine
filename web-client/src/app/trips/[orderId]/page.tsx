import type { Metadata } from "next";

import CancelOrder from "@/components/trips/cancel-order";
import OrderError from "@/components/trips/order-error";
import OrderSummary from "@/components/trips/order-summary";
import Ticket from "@/components/trips/ticket";
import { backend } from "@/lib/api/server";
import type { OrderResponse } from "@/lib/types";

export const metadata: Metadata = { title: "Voyage | Trip details" };

export default async function TripPage({ params }: PageProps<"/trips/[orderId]">) {
  const { orderId } = await params;
  let order: OrderResponse;
  try {
    order = await backend<OrderResponse>(`/orders/${encodeURIComponent(orderId)}`);
  } catch (error) {
    return <OrderError error={error} path={`/trips/${orderId}`} />;
  }

  return (
    <div className="mx-auto grid w-full max-w-7xl gap-8">
      <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
        <Ticket order={order} />
        <OrderSummary order={order} />
      </div>
      {!order.cancelled_at && <CancelOrder orderId={order.id} />}
    </div>
  );
}
