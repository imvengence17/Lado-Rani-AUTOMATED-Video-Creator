"use client";

import { useEffect, useState } from "react";
import { Download, Trash2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, getExportDownloadUrl, ProjectSummary } from "@/lib/api";

interface ExportItem {
  id: string;
  filename: string;
  export_type: string;
  codec: string;
  resolution: string;
  size_bytes: number;
  validated: boolean;
}

export default function ExportCenterPage() {
  const [exportsList, setExportsList] = useState<ExportItem[]>([]);
  const [deletingId, setDeletingId] = useState<string | null>(null);

  useEffect(() => {
    async function load() {
      const projects = await apiFetch<ProjectSummary[]>("/api/projects");
      const all: ExportItem[] = [];
      for (const p of projects.slice(0, 8)) {
        const detail = await apiFetch<{ exported_files: ExportItem[] }>(`/api/projects/${p.id}`);
        all.push(...detail.exported_files);
      }
      setExportsList(all);
    }
    load().catch(() => {});
  }, []);

  async function handleDelete(id: string) {
    setDeletingId(id);
    try {
      await apiFetch(`/api/exports/${id}`, { method: "DELETE" });
      setExportsList((prev) => prev.filter((item) => item.id !== id));
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <AppShell title="Export Center">
      <div className="space-y-4 rounded-xl border border-borderSubtle bg-elevated p-6">
        <h2 className="font-display text-lg font-bold text-white">Rendered MP4 & Editable Project Exports</h2>
        {exportsList.length === 0 ? (
          <p className="text-sm text-slate-400">No exports generated yet.</p>
        ) : (
          <div className="space-y-3">
            {exportsList.map((e) => (
              <div
                key={e.id}
                className="flex items-center justify-between gap-4 rounded-lg border border-borderSubtle bg-surface p-4"
              >
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold text-white">{e.filename}</div>
                  <div className="font-mono text-xs text-slate-400">
                    {e.export_type} • {e.codec} • {e.resolution} • {(e.size_bytes / 1024).toFixed(1)} KB
                  </div>
                </div>
                <div className="flex shrink-0 items-center gap-2.5">
                  <a
                    href={getExportDownloadUrl(e.id)}
                    aria-label={`Download ${e.filename}`}
                    title="Download"
                    className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-brand-primary text-white transition hover:bg-brand-hover active:scale-95"
                  >
                    <Download className="h-4 w-4" />
                  </a>
                  <button
                    type="button"
                    disabled={deletingId === e.id}
                    onClick={() => handleDelete(e.id)}
                    aria-label={`Delete ${e.filename}`}
                    title="Delete"
                    className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-borderSubtle bg-elevated text-slate-300 transition hover:border-brand-primary hover:text-brand-primary active:scale-95 disabled:opacity-50"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                  <StatusBadge status={e.validated ? "COMPLETED" : "QUEUED"} />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
