"use client";
import { box } from "@/lib/styles";

import { useRouter } from "next/navigation";
import { useState } from "react";

import Notice from "@/components/ui/notice";
import { ApiError, loginUrl } from "@/lib/api/client";
import { useBookingDraft, type BookingDraft } from "@/lib/booking/draft";
import { loadSeatMaps, seatsOffered } from "@/lib/booking/seat-maps";
import type { Gender, OrderPassenger, Title } from "@/lib/types";

import StepGate from "./step-gate";

const TITLES: { value: Title; label: string }[] = [
  { value: "mr", label: "Mr" },
  { value: "ms", label: "Ms" },
  { value: "mrs", label: "Mrs" },
  { value: "miss", label: "Miss" },
  { value: "dr", label: "Dr" },
];

type Errors = Partial<Record<keyof OrderPassenger, string>>;

const PHONE = /^\+[1-9]\d{6,14}$/;
const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

// Country calling codes for the mobile number picker, Nepal first.
const CALLING_CODES = [
  "+977", "+91", "+61", "+64", "+1", "+44", "+353", "+49", "+33", "+34", "+39", "+31", "+41", "+46", "+47", "+45",
  "+971", "+974", "+966", "+965", "+973", "+968", "+65", "+60", "+66", "+62", "+63", "+84", "+852", "+86", "+81",
  "+82", "+880", "+94", "+92", "+975", "+960", "+27", "+20", "+90", "+7", "+55", "+52",
];
// Longest first, so "+852" wins over a shorter code it starts with.
const CODES_BY_LENGTH = [...CALLING_CODES].sort((a, b) => b.length - a.length);

// The form keeps one phone string ("+9779801234567"); the picker shows it as a code plus the rest.
function splitPhone(phone: string) {
  const code = CODES_BY_LENGTH.find((candidate) => phone.startsWith(candidate)) ?? CALLING_CODES[0];
  return { code, local: phone.startsWith(code) ? phone.slice(code.length) : phone.replace(/^\+/, "") };
}

export function normalisePhone(value: string) {
  // Accept "+977 980-123 4567" and send "+9779801234567".
  const trimmed = value.trim();
  return (trimmed.startsWith("+") ? "+" : "") + trimmed.replace(/\D/g, "");
}

function validate(passenger: OrderPassenger, today: string): Errors {
  const errors: Errors = {};
  if (!passenger.given_name.trim()) errors.given_name = "Enter the first name shown on the passport or ID.";
  if (!passenger.family_name.trim()) errors.family_name = "Enter the last name shown on the passport or ID.";
  if (!passenger.born_on) errors.born_on = "Enter a date of birth.";
  else if (passenger.born_on >= today) errors.born_on = "Date of birth must be in the past.";
  if (!passenger.gender) errors.gender = "Choose the gender shown on the passport.";
  if (!EMAIL.test(passenger.email)) errors.email = "Enter an email address like name@example.com.";
  if (!PHONE.test(normalisePhone(passenger.phone_number))) errors.phone_number = "Enter a mobile number with its country code.";
  return errors;
}

function blank(id: string): OrderPassenger {
  // No gender yet: the traveller picks it from "Select gender".
  return { id, title: "mr", gender: "" as Gender, given_name: "", family_name: "", born_on: "", email: "", phone_number: "" };
}

// Sized and styled like the flight search page: small caps labels, 14px fields.
const label = "grid min-w-0 gap-2 text-[11px] font-semibold tracking-wider text-ink uppercase";
const field =
  "h-11 min-w-0 rounded-md border border-[#e6d9cf] bg-white/70 px-3.5 text-[14px] font-medium tracking-normal normal-case outline-none transition-[border-color,box-shadow] duration-150 placeholder:font-normal placeholder:text-[#8f857d] focus:border-brown focus:shadow-[0_0_0_3px_#6b3d1e1f] aria-invalid:border-danger motion-reduce:transition-none";
const input = `${field} w-full text-ink`;

// A native select with our own chevron. `placeholder` greys the text while
// nothing is chosen; `attached` squares the right edge to join an input.
function Select({
  className = "",
  placeholder = false,
  attached = false,
  ...props
}: React.ComponentProps<"select"> & { placeholder?: boolean; attached?: boolean }) {
  return (
    <span className={`relative grid ${className}`}>
      <select
        {...props}
        className={`${field} w-full cursor-pointer appearance-none pr-9 ${placeholder ? "text-[#8f857d]" : "text-ink"} ${attached ? "rounded-r-none" : ""}`}
      />
      <svg viewBox="0 0 12 12" className="pointer-events-none absolute top-1/2 right-3.5 size-3 -translate-y-1/2 text-ink" aria-hidden="true">
        <path d="m2 4 4 4 4-4" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </span>
  );
}

function FormField({ text, error, children }: { text: string; error?: string; children: React.ReactNode }) {
  return (
    <label className={label}>
      {text}
      {children}
      {error && <span className="text-[12px] font-medium tracking-normal text-danger normal-case">{error}</span>}
    </label>
  );
}

export const PASSENGER_FORM_ID = "passenger-form";

function PassengerForm({ draft, offerId }: { draft: BookingDraft; offerId: string }) {
  const router = useRouter();
  const offerPassengers = draft.priced!.offer.passengers;
  const ids = offerPassengers.map((passenger) => passenger.id);
  // "Main traveller.", "Adult.", "Child, age 7.": children are the passengers that carry an age.
  const subtitles = offerPassengers.map((passenger, index) =>
    index === 0 ? "Main traveller." : passenger.age != null ? `Child, age ${passenger.age}.` : "Adult.",
  );
  const [passengers, setPassengers] = useState<OrderPassenger[]>(() =>
    ids.map((id) => draft.passengers.find((saved) => saved.id === id) ?? blank(id)),
  );
  const [shareContact, setShareContact] = useState(ids.length > 1);
  const [errors, setErrors] = useState<Errors[]>([]);
  // Set once the details are valid, while deciding between seats and review.
  const [leaving, setLeaving] = useState(false);
  const [, updateDraft] = useBookingDraft(offerId);
  const today = new Date().toISOString().slice(0, 10);

  function set(index: number, field: keyof OrderPassenger, value: string) {
    setPassengers((list) => list.map((passenger, i) => (i === index ? { ...passenger, [field]: value } : passenger)));
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (leaving) return;
    const lead = passengers[0];
    const ready = passengers.map((passenger) => ({
      ...passenger,
      given_name: passenger.given_name.trim(),
      family_name: passenger.family_name.trim(),
      email: (shareContact ? lead.email : passenger.email).trim(),
      phone_number: normalisePhone(shareContact ? lead.phone_number : passenger.phone_number),
    }));
    const found = ready.map((passenger) => validate(passenger, today));
    setErrors(found);
    if (found.some((entry) => Object.keys(entry).length)) {
      document.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
      return;
    }
    updateDraft((current) => ({ ...current, passengers: ready }));
    setLeaving(true);
    try {
      // Usually already loaded while the form was being filled in.
      if (seatsOffered(await loadSeatMaps(offerId))) {
        router.push(`/booking/${offerId}/seats`);
        return;
      }
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        router.replace(loginUrl());
        return;
      }
      // Seat maps failed: book without seats, as the seat step would.
    }
    // No seat choice for this flight: skip the seat step entirely.
    updateDraft((current) => ({ ...current, seats: {}, seatsReviewed: true }));
    router.push(`/booking/${offerId}/review`);
  }

  return (
    // The submit button ("Continue to seats") lives in the trip summary beside the form.
    <form id={PASSENGER_FORM_ID} onSubmit={submit} className="grid gap-6" noValidate>
      <h1 className="sr-only">Who&apos;s travelling?</h1>

      {passengers.map((passenger, index) => {
        const error = errors[index] ?? {};
        const showContact = index === 0 || !shareContact;
        const phone = splitPhone(passenger.phone_number);
        return (
          <fieldset
            key={passenger.id}
            className={`${box} grid gap-6 p-6 sm:p-8`}
          >
            <legend className="sr-only">Passenger {index + 1}</legend>
            <div className="grid gap-1" aria-hidden="true">
              <p className="font-sporting text-[26px] leading-tight font-bold">Passenger {index + 1}</p>
              <p className="text-[14px] text-[#6f625a]">{subtitles[index]}</p>
            </div>

            <div className="grid gap-5 sm:grid-cols-[120px_minmax(0,1fr)_minmax(0,1fr)]">
              <FormField text="Title">
                <Select value={passenger.title} onChange={(event) => set(index, "title", event.target.value)}>
                  {TITLES.map((title) => (
                    <option key={title.value} value={title.value}>
                      {title.label}
                    </option>
                  ))}
                </Select>
              </FormField>
              <FormField text="First and middle names" error={error.given_name}>
                <input
                  className={input}
                  value={passenger.given_name}
                  placeholder="e.g. Jenish"
                  autoComplete={index === 0 ? "given-name" : "off"}
                  aria-invalid={Boolean(error.given_name)}
                  onChange={(event) => set(index, "given_name", event.target.value)}
                />
              </FormField>
              <FormField text="Last name" error={error.family_name}>
                <input
                  className={input}
                  value={passenger.family_name}
                  placeholder="e.g. Adhikari"
                  autoComplete={index === 0 ? "family-name" : "off"}
                  aria-invalid={Boolean(error.family_name)}
                  onChange={(event) => set(index, "family_name", event.target.value)}
                />
              </FormField>
            </div>

            <div className="grid gap-5 sm:grid-cols-2">
              <FormField text="Date of birth" error={error.born_on}>
                <input
                  className={input}
                  type="date"
                  max={today}
                  value={passenger.born_on}
                  aria-invalid={Boolean(error.born_on)}
                  onChange={(event) => set(index, "born_on", event.target.value)}
                />
              </FormField>
              <FormField text="Gender (as on passport)" error={error.gender}>
                <Select
                  placeholder={!passenger.gender}
                  value={passenger.gender}
                  aria-invalid={Boolean(error.gender)}
                  onChange={(event) => set(index, "gender", event.target.value)}
                >
                  <option value="" disabled>
                    Select gender
                  </option>
                  <option value="f">Female</option>
                  <option value="m">Male</option>
                </Select>
              </FormField>
            </div>

            {showContact && (
              <div className="grid gap-5 sm:grid-cols-2">
                <FormField text="Email" error={error.email}>
                  <input
                    className={input}
                    type="email"
                    value={passenger.email}
                    placeholder="e.g. name@example.com"
                    autoComplete={index === 0 ? "email" : "off"}
                    aria-invalid={Boolean(error.email)}
                    onChange={(event) => set(index, "email", event.target.value)}
                  />
                </FormField>
                <div className={label}>
                  <span id={`phone-${passenger.id}`}>Mobile number</span>
                  <div className="flex">
                    <Select
                      aria-label="Country code"
                      className="w-26 shrink-0"
                      attached
                      value={phone.code}
                      onChange={(event) => set(index, "phone_number", event.target.value + phone.local)}
                    >
                      {CALLING_CODES.map((code) => (
                        <option key={code} value={code}>
                          {code}
                        </option>
                      ))}
                    </Select>
                    <input
                      className={`${input} -ml-px rounded-l-none`}
                      type="tel"
                      inputMode="tel"
                      value={phone.local}
                      placeholder="9801234567"
                      aria-labelledby={`phone-${passenger.id}`}
                      autoComplete={index === 0 ? "tel-national" : "off"}
                      aria-invalid={Boolean(error.phone_number)}
                      onChange={(event) => set(index, "phone_number", phone.code + event.target.value.replace(/[^\d\s-]/g, ""))}
                    />
                  </div>
                  {error.phone_number && (
                    <span className="text-[12px] font-medium tracking-normal text-danger normal-case">{error.phone_number}</span>
                  )}
                </div>
              </div>
            )}

            {index === 0 && ids.length > 1 && (
              <label className="flex cursor-pointer items-center gap-3 text-[14px]">
                <input
                  type="checkbox"
                  className="grid size-4.5 shrink-0 cursor-pointer appearance-none place-content-center rounded-[4px] border border-[#d9c6ba] bg-white transition-colors before:hidden before:h-2 before:w-1 before:-translate-y-px before:rotate-45 before:border-r-2 before:border-b-2 before:border-cream checked:border-brown checked:bg-brown checked:before:block focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown motion-reduce:transition-none"
                  checked={shareContact}
                  onChange={(event) => setShareContact(event.target.checked)}
                />
                Use these contact details for every traveller
              </label>
            )}
          </fieldset>
        );
      })}

      {errors.some((entry) => Object.keys(entry).length) && (
        <Notice tone="error">Some details need fixing. The fields are marked above.</Notice>
      )}
    </form>
  );
}

export default function PassengerStep({ offerId }: { offerId: string }) {
  const [draft] = useBookingDraft(offerId);
  return (
    <StepGate draft={draft} offerId={offerId}>
      {(ready) => <PassengerForm draft={ready} offerId={offerId} />}
    </StepGate>
  );
}
