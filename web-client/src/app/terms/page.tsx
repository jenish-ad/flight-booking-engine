import { page, pageTitle } from "@/lib/styles";
import type { Metadata } from "next";

import Navbar from "@/components/layout/navbar";

export const metadata: Metadata = {
  title: "Terms and Conditions | Voyage",
  description: "The terms for searching, booking and cancelling flights with Voyage.",
};

// Plain-language draft written from how the app works. Have it reviewed by
// someone qualified before taking real bookings.
const sections = [
  {
    title: "Using Voyage",
    body: [
      "Voyage lets you search flight offers, choose seats and book flights with airlines. By using the site you agree to these terms.",
      "Use Voyage for your own travel or travel you are authorised to book for others.",
    ],
  },
  {
    title: "Your account",
    body: [
      "You need an account to book, choose seats and manage trips. Keep your password private; you are responsible for bookings made from your account.",
      "Give accurate traveller details. Names must match each traveller's passport or ID, or the airline may refuse boarding.",
    ],
  },
  {
    title: "Prices and offers",
    body: [
      "Prices come from airlines and can change until a booking is confirmed. An offer is held for a limited time while you book; if it expires, search again for the current price.",
      "The total shown before you confirm is the amount you will pay, including any seats you selected.",
    ],
  },
  {
    title: "Bookings",
    body: [
      "Your contract for the flight is with the airline, and their conditions of carriage apply to your journey.",
      "A booking is confirmed once you see a booking reference. You can find it at any time in My trips.",
    ],
  },
  {
    title: "Changes and cancellations",
    body: [
      "You can cancel a booking from its page in My trips. Whether you get a refund, and how much, depends on the airline's fare rules; Voyage shows the refund amount before you confirm the cancellation.",
      "Airlines can change schedules. If your flight changes, check the details in My trips.",
    ],
  },
  {
    title: "Changes to these terms",
    body: ["We may update these terms. The version on this page applies to bookings made after the update."],
  },
];

export default function TermsPage() {
  return (
    <>
      <Navbar />
      <main className={`${page} grid content-start gap-10`}>
        <h1 className={`${pageTitle} max-w-2xl`}>Terms and Conditions</h1>

        <div className="grid max-w-3xl gap-8">
          {sections.map((section, index) => (
            <section key={section.title} className="grid gap-3 border-t border-line pt-6">
              <h2 className="flex items-baseline gap-3 font-sporting font-semibold text-balance">
                <span className="font-serif text-xl text-clay">{index + 1}.</span>
                {section.title}
              </h2>
              {section.body.map((paragraph) => (
                <p key={paragraph} className="leading-relaxed text-slate">
                  {paragraph}
                </p>
              ))}
            </section>
          ))}
        </div>
      </main>
    </>
  );
}
