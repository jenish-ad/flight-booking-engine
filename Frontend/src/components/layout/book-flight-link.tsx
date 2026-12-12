"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// Pages where you're already searching or booking, so the button is just a distraction.
const HIDDEN_ON = ["/flights", "/booking"];

// The navbar's "Book a flight" button. Hidden on the search page and through
// checkout (including the confirmation page).
export default function BookFlightLink() {
  const pathname = usePathname();
  if (HIDDEN_ON.some((path) => pathname === path || pathname.startsWith(`${path}/`))) return null;

  // The black fill is a layer behind the text. On hover it slides out to the
  // right, leaving the button see-through inside its hairline border, and
  // the text turns black.
  return (
    <Link
      href="/flights"
      className="relative isolate inline-flex h-9 items-center overflow-hidden rounded-[3px] border-[0.5px] border-[#141110]/35 px-4 text-[14px] font-medium whitespace-nowrap text-cream transition-[color,scale] duration-700 ease-out-expo before:absolute before:inset-0 before:-z-1 before:origin-right before:bg-[#141110] before:transition-transform before:duration-700 before:ease-out-expo hover:text-[#141110] hover:before:scale-x-0 focus-visible:text-[#141110] focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#141110] focus-visible:before:scale-x-0 active:scale-[0.97] motion-reduce:transition-none motion-reduce:before:transition-none lg:h-9.5"
    >
      Book a flight
    </Link>
  );
}
