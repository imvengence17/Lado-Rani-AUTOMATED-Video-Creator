"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-6 text-center text-white">
      <div className="rounded-full border border-brand-primary/40 bg-brand-primary/15 px-4 py-1 font-mono text-xs font-semibold text-rose-300">
        STUDIO ERROR
      </div>
      <h1 className="mt-4 font-display text-3xl font-bold text-white">Something went wrong</h1>
      <p className="mt-2 max-w-md text-sm text-slate-400">{error.message || "An unexpected error occurred."}</p>
      <button
        onClick={reset}
        className="mt-6 rounded-xl bg-brand-primary px-6 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-hover"
      >
        Try Again
      </button>
    </div>
  );
}
