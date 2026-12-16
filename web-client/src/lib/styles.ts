// Tailwind class strings for controls that many pages share, so a style is
// changed in one place. Use them as className={btn} or `${btn} ${btnPrimary}`.
//
// Careful when adding classes next to one of these: if two utilities set the
// same property (`${btn} px-4` sets padding twice), Tailwind's own CSS order
// decides which wins, not the order in className. To change part of a style,
// build it from the *Base string instead, as seat-step.tsx does.

export const textLink = "text-[13px] font-semibold text-brown underline-offset-6";

// Flight search form: a cell with an icon beside its label and value.
export const searchFieldBase =
  "flex min-w-0 items-center gap-3.5 rounded-md px-4 py-2.5 text-[14px] font-medium text-ink transition-colors duration-200 hover:bg-white/70 focus-within:bg-white sm:px-5 motion-reduce:transition-none";
export const searchField = `${searchFieldBase} cursor-text`;
export const searchInput =
  "h-6 w-full min-w-0 rounded-none border-0 bg-transparent p-0 text-[14px] font-normal text-ink outline-none placeholder:text-[#8f857d] disabled:text-[#8f857d]";

// Buttons: btn sets the shape, a colour string sets the look.
export const btnBase =
  "inline-flex cursor-pointer items-center justify-center gap-2 text-sm font-semibold whitespace-nowrap transition-colors duration-200 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brown disabled:cursor-not-allowed disabled:opacity-55 motion-reduce:transition-none";
export const btn = `${btnBase} rounded-xl px-5 py-3`;
export const btnPrimary = "bg-brown text-cream hover:bg-brown-dark";
export const btnSecondary = "border border-line bg-paper text-brown hover:bg-mist";
export const btnDanger = "bg-danger text-cream hover:bg-[#8a3426]";

export const fieldInputBase =
  "h-11 min-w-0 rounded-xl border border-line bg-paper text-sm font-medium text-ink outline-none transition-[border-color,box-shadow] duration-150 placeholder:font-normal placeholder:text-[#a7aca6] focus:border-brown focus:shadow-[0_0_0_3px_#6b3d1e26] aria-invalid:border-danger motion-reduce:transition-none";
export const fieldInput = `${fieldInputBase} w-full px-3.5`;

export const panel = "rounded-2xl border border-line bg-paper";

// The soft cream card used by the booking flow and trip details.
export const box =
  "rounded-lg border border-[#e6d9cf] bg-[#fcf8f5]/85 shadow-[0_10px_30px_-22px_#5a2d1640] backdrop-blur-sm";

// A page's <main>: centred, padded column.
export const page = "mx-auto w-full max-w-295 flex-1 px-[5%] py-10 sm:py-14 xl:px-0";
export const pageTitle =
  "font-sporting text-[30px] leading-[1.02] font-bold tracking-[-0.03em] text-balance sm:text-[40px]";

// Heading of the sign-in, register and password pages.
export const authTitle =
  "font-sporting text-4xl leading-[1.02] font-semibold tracking-[-0.03em] text-balance";
