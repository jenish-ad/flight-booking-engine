import { page } from "@/lib/styles";
import Navbar from "@/components/layout/navbar";

export default function TicketsLayout({ children }: LayoutProps<"/tickets">) {
  return (
    <>
      <Navbar />
      <main className={`${page} grid content-start gap-8`}>{children}</main>
    </>
  );
}
