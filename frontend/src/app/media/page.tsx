"use client";

import { useEffect, useState } from "react";
import { Film } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ProjectSummary } from "@/lib/api";

export default function MediaLibraryPage() {
  const [assets, setAssets] = useState<Array<{ id: string; original_filename: string; duration_seconds: number; width: number; height: number; projectName: string }>>([]);

  useEffect(() => {
    async function load() {
      const projects = await apiFetch<ProjectSummary[]>("/api/projects");
      const all: typeof assets = [];
      for (const p of projects.slice(0, 8)) {
        const detail = await apiFetch<{ media_assets: typeof assets }>(`/api/projects/${p.id}`);
        for (const a of detail.media_assets) {
          all.push({ ...a, projectName: p.name });
        }
      }
      setAssets(all);
    }
    load().catch(() => {});
  }, []);

  return (
    <AppShell title="Media Library">
      {assets.length === 0 ? (
        <div className="rounded-xl border border-dashed border-borderSubtle bg-elevated p-12 text-center text-sm text-slate-400">
          No source clips uploaded yet.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {assets.map((a) => (
            <div key={a.id} className="rounded-xl border border-borderSubtle bg-elevated p-4 transition hover:border-brand-primary/50">
              <div className="mb-3 flex h-24 items-center justify-center rounded-lg bg-surface">
                <Film className="h-6 w-6 text-brand-primary" />
              </div>
              <div className="truncate text-sm font-semibold text-white">{a.original_filename}</div>
              <div className="mt-1 font-mono text-[11px] text-slate-400">
                {a.duration_seconds.toFixed(1)}s • {a.width}×{a.height}
              </div>
              <div className="mt-2 truncate text-[11px] text-brand-primary">{a.projectName}</div>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
