// MOCK DATA: card and cash have no backend yet; eSewa and Khalti are real
// (POST /payments/esewa, POST /payments/khalti).

export type PaymentMethod = "card" | "esewa" | "khalti" | "cash";

// Wallets that take a real payment first, in NPR, before the flight is booked.
export const walletNames: Partial<Record<PaymentMethod, string>> = { esewa: "eSewa", khalti: "Khalti" };

export interface PaymentOption {
  value: PaymentMethod;
  label: string;
  description: string;
}

export const paymentOptions: PaymentOption[] = [
  { value: "card", label: "Card", description: "Pay now with a debit or credit card." },
  { value: "esewa", label: "eSewa", description: "Pay now in rupees from your eSewa wallet." },
  { value: "khalti", label: "Khalti", description: "Pay now in rupees from your Khalti wallet." },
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
