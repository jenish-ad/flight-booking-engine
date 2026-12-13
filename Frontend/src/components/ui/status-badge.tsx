const styles: Record<string, string> = {
  confirmed: "bg-ok-soft text-brown-dark",
  cancelled: "bg-danger-soft text-danger",
  ready: "bg-ok-soft text-brown-dark",
  processing: "bg-warn-soft text-[#6b4a12]",
  failed: "bg-danger-soft text-danger",
};

export default function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`inline-flex rounded-full px-2.5 py-1 text-xs font-semibold capitalize ${styles[status] ?? "bg-mist text-slate"}`}>
      {status}
    </span>
  );
}
