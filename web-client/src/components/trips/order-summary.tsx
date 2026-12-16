import { box } from "@/lib/styles";
import { formatMoney, instant, travellersLabel } from "@/lib/format";
import type { OrderResponse } from "@/lib/types";

// The card beside the ticket: reference, travellers, total and when it was
// booked. Sans heading, serif rows, to sit with the ticket.
export default function OrderSummary({ order }: { order: OrderResponse }) {
  const rows: [string, string][] = [["Booking reference", order.booking_reference]];
  if (order.passengers?.length) rows.push(["Passengers", travellersLabel(order.passengers)]);

  return (
    <aside className={`${box} grid content-start gap-3 p-6`}>
      <h2 className="font-sporting text-[21px] leading-tight font-bold tracking-tighter whitespace-nowrap text-balance">Booking summary</h2>
      <dl className="grid font-serif text-[15px] [&>div]:flex [&>div]:items-baseline [&>div]:justify-between [&>div]:gap-4 [&>div]:py-3 [&>div+div]:border-t [&>div+div]:border-[#ead8cd]">
        {rows.map(([term, value]) => (
          <div key={term}>
            <dt>{term}</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
        <div className="py-4!">
          <dt className="text-[22px] font-bold">{order.cancelled_at ? "Total paid" : "Total"}</dt>
          <dd className="text-[22px] font-bold tabular-nums">{formatMoney(order.total_amount, order.total_currency)}</dd>
        </div>
        <div>
          <dt>Booked</dt>
          <dd className="font-semibold">{instant(order.created_at)}</dd>
        </div>
        {order.cancelled_at && (
          <div>
            <dt>Cancelled</dt>
            <dd className="font-semibold">{instant(order.cancelled_at)}</dd>
          </div>
        )}
      </dl>
    </aside>
  );
}
