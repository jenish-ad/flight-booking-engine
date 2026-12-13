// MOCK DATA: no backend until payments/tickets/admin are implemented

export type PaymentMethod = "card" | "cash";

export interface PaymentOption {
  value: PaymentMethod;
  label: string;
  description: string;
}

export const paymentOptions: PaymentOption[] = [
  { value: "card", label: "Card", description: "Pay now with a debit or credit card." },
  { value: "cash", label: "Cash", description: "Hold the booking and pay at a Voyage office." },
];

export const cashInstructions = {
  deadlineHours: 24,
  office: "Voyage Travel Desk, Durbar Marg, Kathmandu",
  hours: "Sunday to Friday, 10:00–17:00",
  steps: [
    "Bring your booking reference and a photo ID for each traveller.",
    "Pay the full amount in the fare's currency or the local equivalent.",
    "We email the e-ticket once the payment is recorded.",
  ],
};
