"use client";
import { btn, btnPrimary, fieldInput } from "@/lib/styles";

import { useState } from "react";

import Field from "@/components/ui/field";
import Notice from "@/components/ui/notice";
import { api, ApiError, loginUrl } from "@/lib/api/client";
import type { Message } from "@/lib/types";

const MIN_PASSWORD = 8;

export default function ChangePasswordForm() {
  const [error, setError] = useState("");
  const [done, setDone] = useState("");
  const [pending, setPending] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const formElement = event.currentTarget;
    const form = new FormData(formElement);
    const oldPassword = String(form.get("old") ?? "");
    const newPassword = String(form.get("password") ?? "");
    const confirmPassword = String(form.get("confirm") ?? "");
    setDone("");
    if (newPassword !== confirmPassword) {
      setError("The two new passwords don't match.");
      return;
    }
    if (newPassword === oldPassword) {
      setError("Choose a new password that's different from the current one.");
      return;
    }

    setPending(true);
    setError("");
    try {
      const { message } = await api<Message>("/change-password", {
        method: "POST",
        json: { old_password: oldPassword, new_password: newPassword, confirm_password: confirmPassword },
      });
      setDone(message);
      formElement.reset();
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        window.location.assign(loginUrl());
        return;
      }
      setError(err instanceof Error ? err.message : "The booking service is not reachable. Try again in a moment.");
    } finally {
      setPending(false);
    }
  }

  return (
    <form onSubmit={submit} className="grid gap-5">
      {error && <Notice tone="error">{error}</Notice>}
      {done && <Notice tone="success">{done}</Notice>}

      <Field label="Current password">
        <input className={fieldInput} type="password" name="old" autoComplete="current-password" required />
      </Field>
      <Field label="New password" hint={`At least ${MIN_PASSWORD} characters.`}>
        <input className={fieldInput} type="password" name="password" autoComplete="new-password" minLength={MIN_PASSWORD} maxLength={72} required />
      </Field>
      <Field label="Confirm new password">
        <input className={fieldInput} type="password" name="confirm" autoComplete="new-password" required />
      </Field>

      <button type="submit" className={`${btn} ${btnPrimary} justify-self-start`} disabled={pending}>
        {pending ? "Saving…" : "Change password"}
      </button>
    </form>
  );
}
