import { page } from "@/lib/styles";
import Navbar from "@/components/layout/navbar";

export default function TripsLayout({ children }: LayoutProps<"/trips">) {
  return (
    <>
      <Navbar />
      <main className={`${page} grid content-start gap-8`}>{children}</main>
    </>
  );
}
