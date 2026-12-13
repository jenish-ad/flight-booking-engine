import { pageTitle, panel } from "@/lib/styles";
import type { Metadata } from "next";
import { redirect } from "next/navigation";

import ChangePasswordForm from "@/components/profile/change-password-form";
import Notice from "@/components/ui/notice";
import { getCurrentUser } from "@/lib/api/server";
import type { User } from "@/lib/types";

export const metadata: Metadata = { title: "Voyage | Profile" };

export default async function ProfilePage() {
  let user: User | null;
  try {
    user = await getCurrentUser();
  } catch (error) {
    return (
      <>
        <h1 className={pageTitle}>Profile</h1>
        <Notice tone="error" title="Your profile couldn't be loaded">
          {error instanceof Error ? error.message : "Try again in a moment."}
        </Notice>
      </>
    );
  }
  if (!user) redirect("/login?next=/profile");

  return (
    <>
      <h1 className={pageTitle}>Profile</h1>

      <section className={`${panel} grid gap-1 p-5 sm:p-6`}>
        <h2 className="text-sm text-slate">Email</h2>
        <p className="text-lg font-semibold break-all">{user.email}</p>
      </section>

      <section className={`${panel} grid max-w-xl gap-5 p-5 sm:p-6`}>
        <div className="grid gap-1">
          <h2 className="text-xl font-semibold">Change password</h2>
          <p className="text-sm text-slate">You&apos;ll stay signed in on this device.</p>
        </div>
        <ChangePasswordForm />
      </section>
    </>
  );
}
