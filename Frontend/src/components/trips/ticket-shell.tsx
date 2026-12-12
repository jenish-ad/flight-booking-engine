"use client";

import { useLayoutEffect, useRef, type ReactNode } from "react";

// Wraps the ticket and keeps --tear-y in step with the tear line's position,
// so the left-edge notch (cut in CSS, .ticket-cut) always lines up with it.
export default function TicketShell({ className, children }: { className: string; children: ReactNode }) {
  const ref = useRef<HTMLElement>(null);

  useLayoutEffect(() => {
    const ticket = ref.current;
    const tear = ticket?.querySelector<HTMLElement>("[data-tear]");
    if (!ticket || !tear) return;
    const place = () => {
      const y = tear.getBoundingClientRect().top - ticket.getBoundingClientRect().top + tear.offsetHeight / 2;
      ticket.style.setProperty("--tear-y", `${Math.round(y)}px`);
    };
    place();
    const observer = new ResizeObserver(place);
    observer.observe(ticket);
    return () => observer.disconnect();
  }, []);

  return (
    <article ref={ref} className={className}>
      {children}
    </article>
  );
}
