import Link from "next/link";

import BookFlightLink from "./book-flight-link";
import NavAccount from "./nav-account";
import { navLinkClass } from "./nav-styles";

const links = [
  { href: "/flights", label: "Flights" },
  { href: "/explore", label: "Explore" },
  { href: "/destinations", label: "Destinations" },
  { href: "/about", label: "About us" },
];

// The site navbar on every page: dark type, links on the right next to the
// account menu and a solid "Book a flight" button. `overlay` lays it
// transparently over the home hero photo; `transparent` (pages on the photo
// background: /flights, booking) sticks to the top and stays fully clear;
// otherwise it sticks to the top on the blush page ground.
export default function Navbar({ overlay = false, transparent = false }: { overlay?: boolean; transparent?: boolean }) {
  const position = overlay
    ? "absolute inset-x-0 top-0"
    : transparent
      ? "sticky top-0"
      : "sticky top-0 bg-blush/90 backdrop-blur-md";
  return (
    <header
      data-motion="nav"
      className={`${position} z-50 px-[5%] text-[#1b1613] lg:pr-[8.2%] lg:pl-[5.1%]`}
    >
      <nav className="flex h-14 items-center gap-6 lg:h-16">
        <Link
          href="/"
          className="rounded-sm font-serif text-[24px] leading-none font-semibold tracking-[-0.02em] after:text-[#e8742a] after:content-['.'] focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#1b1613] lg:text-[28px]"
        >
          Voyage
        </Link>

        <ul className="ml-auto hidden items-center gap-7 md:flex xl:gap-8">
          {links.map((link) => (
            <li key={link.label}>
              <Link href={link.href} className={navLinkClass}>
                {link.label}
              </Link>
            </li>
          ))}
        </ul>

        <div className="ml-auto flex items-center gap-5 md:ml-4 xl:ml-6">
          <NavAccount />

          <BookFlightLink />
        </div>
      </nav>
    </header>
  );
}
