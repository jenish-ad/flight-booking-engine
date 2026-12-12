import PhotoBackdrop from "@/components/layout/photo-backdrop";

// Every booking page (travellers, seats, review, confirmation) sits on the home page's photo.
export default function BookingShell({ children }: LayoutProps<"/booking">) {
  return <PhotoBackdrop>{children}</PhotoBackdrop>;
}
