import { page, pageTitle } from "@/lib/styles";
import type { Metadata } from "next";

import { EsewaFailure } from "@/components/booking/payment-return";
import Navbar from "@/components/layout/navbar";

export const metadata: Metadata = { title: "Voyage | Payment not completed" };

// eSewa's failure_url; the backend put our transaction id in it.
export default async function EsewaFailurePage({ searchParams }: PageProps<"/booking/esewa/failure">) {
  const { transaction_uuid } = await searchParams;
  return (
    <>
      <Navbar transparent />
      <main className={`${page} grid content-start gap-6`}>
        <h1 className={pageTitle}>Payment</h1>
        <EsewaFailure transactionUuid={typeof transaction_uuid === "string" ? transaction_uuid : null} />
      </main>
    </>
  );
}
