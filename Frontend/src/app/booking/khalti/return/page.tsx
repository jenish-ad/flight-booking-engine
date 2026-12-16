import { page, pageTitle } from "@/lib/styles";
import type { Metadata } from "next";

import { KhaltiReturn } from "@/components/booking/payment-return";
import Navbar from "@/components/layout/navbar";

export const metadata: Metadata = { title: "Voyage | Confirming payment" };

// Khalti's return_url: it adds ?pidx=...&status=... after payment or cancellation.
export default async function KhaltiReturnPage({ searchParams }: PageProps<"/booking/khalti/return">) {
  const { pidx } = await searchParams;
  return (
    <>
      <Navbar transparent />
      <main className={`${page} grid content-start gap-6`}>
        <h1 className={pageTitle}>Payment</h1>
        <KhaltiReturn pidx={typeof pidx === "string" ? pidx : null} />
      </main>
    </>
  );
}
