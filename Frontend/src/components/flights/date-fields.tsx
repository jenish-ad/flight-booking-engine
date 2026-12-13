"use client";
import { searchFieldBase, searchField, searchInput } from "@/lib/styles";

import { useSyncExternalStore, type ReactNode } from "react";

function localDate() {
  const today = new Date();
  const month = String(today.getMonth() + 1).padStart(2, "0");
  const day = String(today.getDate()).padStart(2, "0");
  return `${today.getFullYear()}-${month}-${day}`;
}

const subscribe = () => () => {};

// A date cell in the search form. Never allows a day before today, nor
// before `min` when given (the return date can't precede the departure).
export default function DateField({
  label,
  name,
  icon,
  value,
  onChange,
  min,
  disabled = false,
  onDisabledClick,
}: {
  label: string;
  name: string;
  icon?: ReactNode;
  value: string;
  onChange: (value: string) => void;
  min?: string;
  disabled?: boolean;
  // Clicking the greyed-out cell (e.g. Return on a one-way trip) calls this.
  onDisabledClick?: () => void;
}) {
  const today = useSyncExternalStore(subscribe, localDate, () => undefined);
  const floor = min && today && min > today ? min : (min ?? today);

  return (
    <label className={disabled ? `${searchFieldBase} cursor-pointer opacity-45` : searchField} onClick={disabled ? onDisabledClick : undefined}>
      {icon}
      <span className="grid min-w-0 flex-1 gap-0.5">
        <span>{label}</span>
        <input
          className={`${searchInput} ${disabled ? "pointer-events-none" : ""}`}
          type="date"
          name={name}
          required={!disabled}
          disabled={disabled}
          min={floor}
          value={disabled ? "" : value}
          onChange={(event) => onChange(event.target.value)}
        />
      </span>
    </label>
  );
}
