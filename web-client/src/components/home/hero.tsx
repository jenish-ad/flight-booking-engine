import Image from "next/image";

import heroSky from "../../../public/images/hero-wing.png";

// Phones and tablets: sized so the longest line ("Every route") nearly fills the width.
const headline = "font-sporting text-[min(11.5vw,5.75rem)] lg:text-[clamp(3rem,6.65vw,8rem)] leading-[0.9] font-bold tracking-tight";

export default function Hero() {
  return (
    <section className="relative isolate flex min-h-svh flex-col overflow-clip bg-[#efe3d6] px-[5%] pt-32 pb-10 text-[#1b1613] lg:block lg:h-svh lg:min-h-180 lg:p-0">
      {/* Sunrise over the clouds from a plane window, shown as is */}
      <Image
        src={heroSky}
        alt=""
        fill
        sizes="100vw"
        loading="eager"
        fetchPriority="high"
        placeholder="blur"
        className="-z-1 object-cover object-[70%_50%] lg:object-center"
      />
      {/* Washes the clouds and wing out toward white so the lower type reads clean */}
      <div className="absolute inset-0 -z-1 bg-[linear-gradient(180deg,#fbf6f000_38%,#fbf6f08c_62%,#fbf6f0d9_85%,#fbf6f0f2_100%)]" aria-hidden="true" />

      <h1 data-motion="heading" className={`${headline} text-balance lg:absolute lg:top-[24.5%] lg:left-[4.2%]`}>
        Every route
        <br />
        starts here
      </h1>

      {/* Slide position marker, 01 of 04 */}
      <div className="absolute top-[25.5%] right-[4%] hidden flex-col items-center gap-2.5 text-[15px] tabular-nums lg:flex" aria-hidden="true">
        01
        <span className="flex flex-col gap-1.5">
          <span className="h-7 w-0.5 bg-[#1b1613]" />
          <span className="h-7 w-0.5 bg-[#1b1613]" />
          <span className="h-7 w-0.5 bg-[#1b1613]/30" />
          <span className="h-7 w-0.5 bg-[#1b1613]/30" />
        </span>
        04
      </div>

      <p className={`${headline} mt-auto pt-16 text-right lg:absolute lg:right-[3.7%] lg:bottom-[12%] lg:mt-0 lg:pt-0`}>
        Compare
        <br />
        and book
      </p>

      <div data-motion="subtitle" className="relative z-1 mt-10 max-w-108 lg:absolute lg:bottom-[6.5%] lg:left-[4.4%] lg:mt-0">
        <h2 className="mb-6 font-sporting text-[26px] leading-[1.12] font-bold tracking-[-0.01em] lg:text-[28px] text-balance">
          From search
          <br />
          to seat
        </h2>
        <p className="font-sporting text-[15px] leading-[1.6] text-[#1b1613]/90">
          Choose your route and dates, compare flights and fares, pick your seats and book, all without leaving Voyage.
        </p>
      </div>
    </section>
  );
}
