import type { EsewaPaymentForm } from "@/lib/types";

// eSewa takes payments through a full-page form POST, not fetch: build the
// server-signed form and submit it, which leaves our site for eSewa's.
export function submitEsewaForm({ action_url, fields }: EsewaPaymentForm) {
  const form = document.createElement("form");
  form.method = "POST";
  form.action = action_url;
  form.hidden = true;
  for (const [name, value] of Object.entries(fields)) {
    const input = document.createElement("input");
    input.type = "hidden";
    input.name = name;
    input.value = value;
    form.appendChild(input);
  }
  document.body.appendChild(form);
  form.submit();
}
