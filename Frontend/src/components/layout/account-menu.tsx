"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import type { User } from "@/lib/types";

import { navLinkClass } from "./nav-styles";

const item = "rounded-xl px-3 py-2.5 text-sm font-medium transition-colors duration-200 motion-reduce:transition-none";

// Navbar account area: "Sign in" when signed out; the email with a menu
// (My trips, Profile, Tickets, Admin, Sign out) when signed in.
export default function AccountMenu({ user, onSignedOut }: { user: User | null; onSignedOut: () => void }) {
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const menu = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent ? event.key === "Escape" : !menu.current?.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  if (!user) {
    return (
      <Link href={`/login?next=${encodeURIComponent(pathname)}`} className={navLinkClass}>
        Sign in
      </Link>
    );
  }

  async function signOut() {
    setSigningOut(true);
    await fetch("/api/auth/logout", { method: "POST" });
    setOpen(false);
    setSigningOut(false);
    onSignedOut();
    router.push("/");
    router.refresh();
  }

  return (
    <div ref={menu} className="relative">
      <button
        type="button"
        className={`${navLinkClass} flex max-w-44 cursor-pointer items-center gap-1.5 ${open ? "after:scale-x-100" : ""}`}
        aria-expanded={open}
        aria-haspopup="menu"
        onClick={() => setOpen((value) => !value)}
      >
        <span className="truncate">{user.email}</span>
        <svg viewBox="0 0 12 12" className={`size-2.5 shrink-0 transition-transform duration-200 ${open ? "rotate-180" : ""}`} aria-hidden="true">
          <path d="m2 4 4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </button>
      {open && (
        <div
          role="menu"
          className="absolute right-0 z-40 mt-3 grid w-56 gap-0.5 rounded-2xl border border-white/15 bg-[#24140a] p-2 text-cream shadow-[0_24px_50px_-20px_#000000cc]"
        >
          <Link role="menuitem" href="/trips" className={`${item} hover:bg-white/6`} onClick={() => setOpen(false)}>
            My trips
          </Link>
          <Link role="menuitem" href="/profile" className={`${item} hover:bg-white/6`} onClick={() => setOpen(false)}>
            Profile
          </Link>
          <Link role="menuitem" href="/tickets" className={`${item} hover:bg-white/6`} onClick={() => setOpen(false)}>
            Tickets
          </Link>
          {user.is_admin && (
            <Link role="menuitem" href="/admin" className={`${item} hover:bg-white/6`} onClick={() => setOpen(false)}>
              Admin
            </Link>
          )}
          <button
            role="menuitem"
            type="button"
            disabled={signingOut}
            onClick={signOut}
            className={`${item} cursor-pointer text-left text-[#f0a48f] hover:bg-[#f0a48f]/10 disabled:opacity-60`}
          >
            {signingOut ? "Signing out…" : "Sign out"}
          </button>
        </div>
      )}
    </div>
  );
}
