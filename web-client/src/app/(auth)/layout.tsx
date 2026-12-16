import Logo from "@/components/layout/logo";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <main className="grid flex-1 md:grid-cols-[minmax(0,5fr)_minmax(0,6fr)]">
      <section className="relative isolate hidden overflow-hidden bg-[#2b180c] p-12 text-cream md:grid md:content-between">
        {/* Same warm glow as the home hero */}
        <div className="absolute inset-0 -z-1 bg-[radial-gradient(ellipse_at_50%_45%,#c27c45_0%,#7a4522_30%,#3a1f0e_60%,#1a0e07_100%)]" aria-hidden="true" />
        <Logo tone="light" />
        <div className="max-w-sm rotate-[-4deg] rounded-2xl bg-paper text-ink shadow-[0_30px_60px_-30px_#000a]">
          <div className="grid grid-cols-[1fr_auto_1fr] items-end gap-3 px-6 pt-6 pb-5">
            <div>
              <p className="text-xs text-slate">From</p>
              <p className="font-serif text-4xl">KTM</p>
            </div>
            <span className="pb-2 text-clay" aria-hidden="true">✈︎</span>
            <div className="text-right">
              <p className="text-xs text-slate">To</p>
              <p className="font-serif text-4xl">DEL</p>
            </div>
          </div>
          <div className="h-3 bg-[radial-gradient(circle,var(--color-line-dashed)_1.5px,transparent_1.6px)] bg-size-[10px_10px] bg-center bg-repeat-x" aria-hidden="true" />
          <div className="grid grid-cols-3 gap-3 px-6 pt-4 pb-6 text-xs">
            <p>
              <span className="block text-slate">Seat</span>
              <span className="font-semibold">14A</span>
            </p>
            <p>
              <span className="block text-slate">Cabin</span>
              <span className="font-semibold">Economy</span>
            </p>
            <p>
              <span className="block text-slate">Passenger</span>
              <span className="font-semibold">You</span>
            </p>
          </div>
        </div>
        <p className="max-w-xs font-display text-2xl leading-tight font-medium text-cream/90 font-stretch-125%">
          Your bookings, seats and cancellations in one place.
        </p>
      </section>
      <section className="grid place-items-center px-[6%] py-14">
        <div className="grid w-full max-w-sm gap-8">
          <div className="md:hidden">
            <Logo />
          </div>
          {children}
        </div>
      </section>
    </main>
  );
}
