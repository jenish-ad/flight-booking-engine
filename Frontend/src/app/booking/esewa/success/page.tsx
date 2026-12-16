import { page, pageTitle } from "@/lib/styles";
import type { Metadata } from "next";

import { EsewaSuccess } from "@/components/booking/payment-return";
import Navbar from "@/components/layout/navbar";

export const metadata: Metadata = { title: "Voyage | Confirming payment" };

// eSewa's success_url: it adds ?data=<base64 signed result>.
export default async function EsewaSuccessPage({ searchParams }: PageProps<"/booking/esewa/success">) {
  const { data } = await searchParams;
  return (
    <>
      <Navbar transparent />
      <main className={`${page} grid content-start gap-6`}>
        <h1 className={pageTitle}>Payment</h1>
        <EsewaSuccess data={typeof data === "string" ? data : null} />
      </main>
    </>
  );
}
