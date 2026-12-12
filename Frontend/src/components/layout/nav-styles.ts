// Shared by the server navbar and the client account menu. Kept out of the
// "use client" file: a server component can't import plain values from one.
// A text link in the navbar; an underline draws in from the left on hover.
export const navLinkClass =
  "relative rounded-sm py-1 font-nav text-[14px] font-medium whitespace-nowrap text-[#1b1613] after:absolute after:inset-x-0 after:bottom-0 after:h-px after:origin-left after:scale-x-0 after:bg-current after:transition-transform after:duration-300 after:ease-out-expo hover:after:scale-x-100 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-[#1b1613] motion-reduce:after:transition-none";
