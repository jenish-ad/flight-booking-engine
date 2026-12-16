"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import type { User } from "@/lib/types";

import AccountMenu from "./account-menu";

// Last known signed-in user, kept outside the component so it survives the
// navbar being unmounted and mounted again when you move between pages.
// undefined = not checked yet (first page load), null = signed out.
let lastUser: User | null | undefined = undefined;

// Asks who is signed in after the page loads, so the navbar never makes a
// page dynamic. Checks again on every navigation (e.g. right after signing in).
export default function NavAccount() {
  const pathname = usePathname();
  // Start from the last known user so a freshly mounted navbar shows the
  // account straight away instead of an empty gap.
  const [user, setUser] = useState<User | null | undefined>(lastUser);

  // Update the state and the module cache together.
  function remember(next: User | null) {
    lastUser = next;
    setUser(next);
  }

  useEffect(() => {
    let active = true;
    fetch("/api/auth/session", { cache: "no-store" })
      .then((response) => response.json())
      .then((body: { user: User | null }) => active && remember(body.user))
      .catch(() => active && remember(null));
    return () => {
      active = false;
    };
  }, [pathname]);

  if (user === undefined) return null;
  return <AccountMenu user={user} onSignedOut={() => remember(null)} />;
}