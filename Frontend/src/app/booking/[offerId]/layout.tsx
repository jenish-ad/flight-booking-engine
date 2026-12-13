import { page } from "@/lib/styles";
import BookingSummary from "@/components/booking/booking-summary";
import Navbar from "@/components/layout/navbar";

export default async function BookingLayout({ children, params }: LayoutProps<"/booking/[offerId]">) {
  const { offerId } = await params;
  return (
    <>
      <Navbar transparent />
      <main className={`${page} grid content-start gap-8`}>
        <div className="grid items-start gap-8 lg:grid-cols-[minmax(0,1fr)_340px]">
          <div className="min-w-0">{children}</div>
          <BookingSummary offerId={offerId} />
        </div>
      </main>
    </>
  );
}
