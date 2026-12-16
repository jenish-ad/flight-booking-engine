import Navbar from "@/components/layout/navbar";
import PhotoBackdrop from "@/components/layout/photo-backdrop";

// A full-page message on the sunrise photo: giant faded display text over a short
// heading. Shared by the 404 page and the pages still under development.
export default function StatusPage({ display, title }: { display: string; title: string }) {
  return (
    // On the landing page's sunrise photo, like /flights and booking.
    <PhotoBackdrop whiter>
      {/* The navbar checks the session in the browser, so this page stays static. */}
      <Navbar transparent />
      <main className="mx-auto grid w-full max-w-295 flex-1 content-start justify-items-center px-[5%] pt-4 pb-10 sm:pt-6 sm:pb-14 xl:px-0">
        {/* The text sits on a soft, edgeless glow of the sky colour, so the wing and
            leaves pass behind it instead of cutting into the letters. */}
        <div className="relative isolate grid justify-items-center gap-3 px-6 text-center before:absolute before:-inset-x-48 before:-inset-y-24 before:-z-1 before:rounded-full before:bg-[radial-gradient(closest-side,#fbf6f0f2_0%,#fbf6f0d9_45%,#fbf6f080_70%,#fbf6f000_100%)] before:blur-2xl">
          {/* Giant display text in warm brown that fades out toward the bottom */}
          <p
            className="bg-[linear-gradient(180deg,#6b3d1ee6_0%,#a8683fb3_45%,#e9c9b000_92%)] bg-clip-text font-nav text-[clamp(9rem,28vw,24rem)] leading-[0.85] font-extrabold tracking-[-0.06em] text-transparent select-none"
            aria-hidden="true"
          >
            {display}
          </p>
          <h1 className="-mt-3 font-sporting text-[18px] leading-[1.05] font-bold tracking-[-0.07em] text-ink sm:text-[24px] text-balance">
            {title}
          </h1>
        </div>
      </main>
    </PhotoBackdrop>
  );
}
