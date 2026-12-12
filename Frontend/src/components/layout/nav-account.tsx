"use client";

import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import type { User } from "@/lib/types";

import AccountMenu from "./account-menu";

// Asks who is signed in after the page loads, so the navbar never makes a
// page dynamic. Checks again on every navigation (e.g. right after signing in).
export default function NavAccount() {
  const pathname = usePathname();
  const [user, setUser] = useState<User | null | undefined>(undefined);

  useEffect(() => {
    let active = true;
    fetch("/api/auth/session", { cache: "no-store" })
      .then((response) => response.json())
      .then((body: { user: User | null }) => active && setUser(body.user))
      .catch(() => active && setUser(null));
    return () => {
      active = false;
    };
  }, [pathname]);

  if (user === undefined) return null;
  return <AccountMenu user={user} onSignedOut={() => setUser(null)} />;
}
