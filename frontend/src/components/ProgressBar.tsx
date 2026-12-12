"use client";

import { motion } from "framer-motion";

export function ProgressBar({
  status,
  progress,
  message,
}: {
  status: string;
  progress: number;
  message: string;
}) {
  return (
    <div className="rounded-xl border border-borderSubtle bg-surface p-4">
      <div className="mb-2 flex items-center justify-between font-mono text-xs">
        <span className="text-brand-primary">{status}</span>
        <span className="text-white">{Math.round(progress)}%</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-borderSubtle">
        <motion.div
          className="h-full rounded-full bg-gradient-to-r from-brand-primary to-white"
          initial={{ width: 0 }}
          animate={{ width: `${Math.min(100, Math.max(0, progress))}%` }}
          transition={{ duration: 0.35 }}
        />
      </div>
      <p className="mt-2 text-xs text-slate-400">{message}</p>
    </div>
  );
}
