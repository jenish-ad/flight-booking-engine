"use client";
import { authTitle, btn, btnPrimary, fieldInput } from "@/lib/styles";

import Link from "next/link";
import { useState } from "react";

import Field from "@/components/ui/field";
import Notice from "@/components/ui/notice";
import { api } from "@/lib/api/client";
import type { Message } from "@/lib/types";

const MIN_PASSWORD = 8;

// New-password form for a reset link the page has already checked.
export default function ResetPasswordForm({ token }: { token: string }) {
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const newPassword = String(form.get("password") ?? "");
    const confirmPassword = String(form.get("confirm") ?? "");
    if (newPassword !== confirmPassword) {
      setError("The two passwords don't match.");
      return;
    }

    setPending(true);
    setError("");
    try {
      const { message } = await api<Message>("/reset-password", {
        method: "POST",
        json: { token, new_password: newPassword, confirm_password: confirmPassword },
      });
      setDone(message);
    } catch (err) {
      setError(err instanceof Error ? err.message : "The booking service is not reachable. Try again in a moment.");
    } finally {
      setPending(false);
    }
  }

  if (done) {
    return (
      <div className="grid gap-5">
        <h1 className={authTitle}>Password updated</h1>
        <Notice tone="success">{done}</Notice>
        <Link href="/login" className={`${btn} ${btnPrimary} w-full`}>
          Sign in
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="grid gap-5">
      <div className="grid gap-2">
        <h1 className={authTitle}>Choose a new password</h1>
        <p className="text-sm text-slate">This link works once. After saving, sign in with your new password.</p>
      </div>

      {error && <Notice tone="error">{error}</Notice>}

      <Field label="New password" hint={`At least ${MIN_PASSWORD} characters.`}>
        <input className={fieldInput} type="password" name="password" autoComplete="new-password" minLength={MIN_PASSWORD} maxLength={72} required autoFocus />
      </Field>
      <Field label="Confirm new password">
        <input className={fieldInput} type="password" name="confirm" autoComplete="new-password" required />
      </Field>

      <button type="submit" className={`${btn} ${btnPrimary} w-full`} disabled={pending}>
        {pending ? "Saving…" : "Save new password"}
      </button>
    </form>
  );
}
