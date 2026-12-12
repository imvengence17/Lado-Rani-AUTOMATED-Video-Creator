"use client";

export function StatusBadge({ status }: { status: string }) {
  const s = status.toUpperCase();
  let cls = "bg-surface text-slate-300 border-borderSubtle";
  if (s === "COMPLETED" || s === "CONNECTED" || s === "READY") {
    cls = "bg-white/10 text-white border-white/25";
  } else if (s === "FAILED" || s === "CANCELLED") {
    cls = "bg-rose-950/80 text-rose-300 border-rose-700/60";
  } else if (s.includes("ANALYS") || s.includes("GENERATING") || s === "EDITING" || s === "RENDERING" || s === "QUALITY_CHECK" || s === "PROCESSING") {
    cls = "bg-brand-primary/20 text-rose-200 border-brand-primary/50";
  }

  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-medium ${cls}`}>
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {s}
    </span>
  );
}
