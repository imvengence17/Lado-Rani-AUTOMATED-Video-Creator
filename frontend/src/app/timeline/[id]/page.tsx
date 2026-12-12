"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ProjectSummary } from "@/lib/api";

interface Track {
  track_index: number;
  track_type: string;
  name: string;
  clips: Array<{ clip_id: string; source_filename: string; timeline_start: number; timeline_end: number; speed: number }>;
}

export default function TimelineEditorPage() {
  const params = useParams<{ id: string }>();
  const [tracks, setTracks] = useState<Track[]>([]);
  const [duration, setDuration] = useState(0);

  useEffect(() => {
    async function load() {
      let targetId = params.id;
      if (targetId === "latest") {
        const list = await apiFetch<ProjectSummary[]>("/api/projects");
        if (!list.length) return;
        targetId = list[0].id;
      }
      const res = await apiFetch<{ plan: { tracks: Track[]; target_duration: number } }>(
        `/api/projects/${targetId}/editing-plan`
      );
      setTracks(res.plan.tracks || []);
      setDuration(res.plan.target_duration || 0);
    }
    load().catch(() => {});
  }, [params.id]);

  return (
    <AppShell title="Timeline Editor">
      <div className="space-y-6">
        <div className="flex items-center justify-between rounded-xl border border-borderSubtle bg-elevated p-5">
          <div>
            <h2 className="font-display text-base font-bold text-white">Multi-Track Timeline</h2>
            <p className="font-mono text-xs text-brand-primary">Duration: {duration.toFixed(2)}s</p>
          </div>
        </div>

        <div className="space-y-3 rounded-xl border border-borderSubtle bg-elevated p-5">
          {tracks.length === 0 ? (
            <p className="text-sm text-slate-400">No timeline tracks yet. Create a project and run a render first.</p>
          ) : (
            tracks.map((tr) => (
              <div key={tr.track_index} className="rounded-lg border border-borderSubtle bg-surface p-3">
                <div className="mb-2 font-mono text-xs text-slate-300">{tr.name} ({tr.track_type})</div>
                <div className="flex flex-wrap gap-2">
                  {tr.clips.map((c) => (
                    <div
                      key={c.clip_id}
                      className="rounded-md border border-brand-primary/60 bg-brand-primary/20 px-3 py-2 font-mono text-xs text-white"
                    >
                      {c.source_filename} • {c.timeline_start.toFixed(1)}s–{c.timeline_end.toFixed(1)}s ({c.speed}x)
                    </div>
                  ))}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
