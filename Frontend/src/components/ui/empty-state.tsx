import type { ReactNode } from "react";

export default function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="grid justify-items-start gap-3 rounded-2xl border border-dashed border-line-dashed bg-paper px-6 py-10 sm:px-10">
      <h2 className="font-sporting text-2xl text-balance">{title}</h2>
      {children && <div className="max-w-prose text-sm leading-relaxed text-slate">{children}</div>}
      {action}
    </div>
  );
}
