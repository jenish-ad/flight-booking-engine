// Card and cash are still mock (booked straight from the Duffel test balance);
// eSewa and Khalti take a real payment first. See review-step.tsx.
"use client";

import { cashInstructions, paymentOptions, walletNames, type PaymentMethod } from "@/data/mockPayment";

export default function PaymentMethodSelector({
  value,
  onChange,
}: {
  value: PaymentMethod;
  onChange: (method: PaymentMethod) => void;
}) {
  return (
    <fieldset className="grid gap-3">
      <legend className="mb-3 text-[11px] font-medium tracking-[0.04em] text-[#6f625a] uppercase">Payment method</legend>
      <div className="grid gap-3 sm:grid-cols-2">
        {paymentOptions.map((option) => (
          <label
            key={option.value}
            className={`flex cursor-pointer items-start gap-3 rounded-md border bg-white/60 px-4 py-3.5 text-[14px] transition-colors motion-reduce:transition-none ${
              value === option.value ? "border-brown" : "border-[#d9c6ba] hover:border-brown/60"
            }`}
          >
            <input
              type="radio"
              name="payment-method"
              value={option.value}
              checked={value === option.value}
              onChange={() => onChange(option.value)}
              className="mt-1 size-4 shrink-0 cursor-pointer accent-brown"
            />
            <span className="grid gap-0.5">
              <span className="font-semibold">{option.label}</span>
              <span className="text-[13px] text-[#6f625a]">{option.description}</span>
            </span>
          </label>
        ))}
      </div>

      {walletNames[value] && (
        <p className="text-[13px] text-[#6f625a]">
          You&apos;ll pay on {walletNames[value]}&apos;s site in Nepali rupees, converted from the fare at today&apos;s rate.
          We book the flight as soon as {walletNames[value]} confirms the payment.
        </p>
      )}

      {value === "cash" && (
        <div className="grid gap-2 rounded-md border border-[#e5cf9f] bg-warn-soft px-4 py-3.5 text-[13px] text-[#6b4a12]">
          <p className="font-semibold">Pay in cash within {cashInstructions.deadlineHours} hours</p>
          <p>
            {cashInstructions.office} · {cashInstructions.hours}
          </p>
          <ol className="grid list-decimal gap-1 pl-5">
            {cashInstructions.steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <p>Unpaid bookings are released after the deadline.</p>
        </div>
      )}
    </fieldset>
  );
}
