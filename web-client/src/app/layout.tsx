import type { Metadata } from "next";
import { Archivo, Geist, Manrope, Newsreader } from "next/font/google";
import localFont from "next/font/local";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

// Archivo has a width axis, used for the stretched hero headlines.
const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  axes: ["wdth"],
});

// Sporting Grotesque (Velvetyne, SIL OFL; licence in ./fonts) for the home
// hero text, with Manrope as the fallback while it loads.
const sportingGrotesque = localFont({
  src: [
    { path: "./fonts/SportingGrotesque-Regular.woff2", weight: "400" },
    { path: "./fonts/SportingGrotesque-Bold.woff2", weight: "700" },
  ],
  variable: "--font-sporting-grotesque",
});

const manrope = Manrope({
  variable: "--font-manrope",
  subsets: ["latin"],
});

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  style: ["normal", "italic"],
});

export const metadata: Metadata = {
  title: "Voyage | Book flights",
  description: "Search flights by airport and travel date with Voyage.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="en" className={`${geistSans.variable} ${newsreader.variable} ${archivo.variable} ${sportingGrotesque.variable} ${manrope.variable} h-full scheme-light scroll-pt-24 scroll-smooth motion-reduce:scroll-auto`}>
      <body className="flex min-h-full flex-col bg-blush font-sans text-ink antialiased text-pretty font-features-['kern','liga'] [text-rendering:optimizeLegibility]">{children}</body>
    </html>
  );
}
