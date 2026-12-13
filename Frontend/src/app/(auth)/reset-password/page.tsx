import { authTitle, btn, btnPrimary } from "@/lib/styles";
import type { Metadata } from "next";
import Link from "next/link";

import ResetPasswordForm from "@/components/auth/reset-password-form";
import Notice from "@/components/ui/notice";
import { backend } from "@/lib/api/server";
import type { ResetTokenStatus } from "@/lib/types";

export const metadata: Metadata = { title: "Voyage | Choose a new password" };

// Checks the emailed token on the server before showing the form, so an
// expired or used link explains itself instead of failing on submit.
export default async function ResetPasswordPage({ searchParams }: PageProps<"/reset-password">) {
  const { token } = await searchParams;
  let status: ResetTokenStatus;
  if (typeof token !== "string" || !/^[\w-]{1,200}$/.test(token)) {
    status = { valid: false, message: "This reset link is incomplete. Open it again from the email." };
  } else {
    try {
      status = await backend<ResetTokenStatus>(`/verify-reset-token/${token}`, { auth: false });
    } catch (error) {
      status = { valid: false, message: error instanceof Error ? error.message : "Try again in a moment." };
    }
  }

  if (!status.valid || typeof token !== "string") {
    return (
      <div className="grid gap-5">
        <h1 className={authTitle}>Reset link not valid</h1>
        <Notice tone="error">{status.message}</Notice>
        <Link href="/forgot-password" className={`${btn} ${btnPrimary} w-full`}>
          Request a new link
        </Link>
      </div>
    );
  }
  return <ResetPasswordForm token={token} />;
}
