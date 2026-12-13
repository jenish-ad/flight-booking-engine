"use client";
import { authTitle, btn, btnPrimary, fieldInput } from "@/lib/styles";

import Link from "next/link";
import { useState } from "react";

import Field from "@/components/ui/field";
import Notice from "@/components/ui/notice";
import { api } from "@/lib/api/client";
import type { Message } from "@/lib/types";

// Asks for an email and requests a reset link. The backend answers the same
// way whether or not the account exists, so we show its message as-is.
export default function ForgotPasswordForm() {
  const [error, setError] = useState("");
  const [sent, setSent] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const email = String(new FormData(event.currentTarget).get("email") ?? "").trim().toLowerCase();
    setPending(true);
    setError("");
    try {
      const { message } = await api<Message>("/forgot-password", { method: "POST", json: { email } });
      setSent(message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The booking service is not reachable. Try again in a moment.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form onSubmit={submit} className="grid gap-5">
      <div className="grid gap-2">
        <h1 className={authTitle}>Reset your password</h1>
        <p className="text-sm text-slate">Enter your account email and we&apos;ll send you a link to choose a new password.</p>
      </div>

      {error && <Notice tone="error">{error}</Notice>}
      {sent ? (
        <Notice tone="success" title="Check your inbox">
          {sent} The link expires in 1 hour.
        </Notice>
      ) : (
        <>
          <Field label="Email">
            <input className={fieldInput} type="email" name="email" autoComplete="email" required autoFocus />
          </Field>
          <button type="submit" className={`${btn} ${btnPrimary} w-full`} disabled={pending}>
            {pending ? "Sending link…" : "Send reset link"}
          </button>
        </>
      )}

      <p className="text-sm text-slate">
        Remembered it?{" "}
        <Link href="/login" className="font-semibold text-brown underline underline-offset-4">
          Sign in
        </Link>
      </p>
    </form>
  );
}
