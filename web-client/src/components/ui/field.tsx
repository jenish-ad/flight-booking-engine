import type { ReactNode } from "react";

export default function Field({
  label,
  hint,
  error,
  children,
  className = "",
}: {
  label: string;
  hint?: string;
  error?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <label className={`grid gap-1.5 text-[13px] font-semibold text-ink ${className}`}>
      {label}
      {children}
      {error ? <span className="text-xs font-medium text-danger">{error}</span> : hint ? <span className="text-xs font-normal text-slate">{hint}</span> : null}
    </label>
  );
}
