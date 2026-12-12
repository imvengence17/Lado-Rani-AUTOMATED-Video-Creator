import Link from "next/link";

export default function NotFound() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-6 text-center text-white studio-grid-bg">
      <div className="rounded-full border border-brand-primary/40 bg-brand-primary/15 px-4 py-1 font-mono text-xs font-semibold text-rose-300">
        404 • ROUTE NOT FOUND
      </div>
      <h1 className="mt-4 font-display text-4xl font-bold tracking-tight text-white">
        This frame does not exist.
      </h1>
      <p className="mt-2 max-w-md text-sm text-slate-400">
        The page you requested was moved, removed, or never existed in LADO RANI Studio.
      </p>
      <Link
        href="/"
        className="mt-6 rounded-xl bg-brand-primary px-6 py-3 text-sm font-semibold text-white transition hover:bg-brand-hover cherry-glow"
      >
        Return to Dashboard
      </Link>
    </div>
  );
}
