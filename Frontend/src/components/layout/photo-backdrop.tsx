import Image from "next/image";
import type { ReactNode } from "react";

import heroWing from "../../../public/images/hero-wing.png";

// The home page's sunrise wing photo as a page background, pinned in place
// while the content scrolls over it. Used by /flights and the booking pages,
// with a frosted <Navbar transparent /> on top.
// `whiter` lays an extra cream-white wash over the whole photo (used by the 404 page).
export default function PhotoBackdrop({ children, whiter = false }: { children: ReactNode; whiter?: boolean }) {
  return (
    <div className="isolate flex min-h-svh flex-col">
      <div className="fixed inset-0 -z-1" aria-hidden="true">
        <Image src={heroWing} alt="" fill sizes="100vw" placeholder="blur" className="object-cover object-[70%_50%] lg:object-center" />
        {/* Exactly the home hero's wash: clear at the top, fading toward white lower down */}
        <div className="absolute inset-0 bg-[linear-gradient(180deg,#fbf6f000_38%,#fbf6f08c_62%,#fbf6f0d9_85%,#fbf6f0f2_100%)]" />
        {whiter && <div className="absolute inset-0 bg-[#fdfaf6]/30" />}
      </div>
      {children}
    </div>
  );
}
