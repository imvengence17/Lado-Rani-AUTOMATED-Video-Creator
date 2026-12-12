"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { ArrowRight, Film, Flame, Plus, Sparkles, Zap } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, JobStatusResponse, ProjectSummary } from "@/lib/api";

const CREATIVE_PRESETS = [
  {
    title: "9:16 Viral Beat-Cut",
    desc: "Fast 128 BPM cuts, center-fill vertical crop, kinetic pacing.",
    href: "/projects/new?ratio=9:16&preset=beat",
    tag: "REELS / SHORTS",
  },
  {
    title: "16:9 Cinema Trailer",
    desc: "Widescreen dramatic pacing with crossfades and color depth.",
    href: "/projects/new?ratio=16:9&preset=cinema",
    tag: "YOUTUBE / FILM",
  },
  {
    title: "1:1 Kinetic Showcase",
    desc: "Punchy square cuts optimized for product & social feeds.",
    href: "/projects/new?ratio=1:1&preset=kinetic",
    tag: "SQUARE FEED",
  },
];

const WAVE_BARS = [32, 68, 45, 90, 58, 76, 40, 95, 62, 48, 84, 52, 74, 38, 88, 60, 44, 72];

export default function DashboardPage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [jobs, setJobs] = useState<JobStatusResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      apiFetch<ProjectSummary[]>("/api/projects"),
      apiFetch<JobStatusResponse[]>("/api/jobs"),
    ])
      .then(([p, j]) => {
        setProjects(p);
        setJobs(j);
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  const completedJobs = jobs.filter((j) => j.status === "COMPLETED").length;
  const activeJobs = jobs.filter((j) => !["COMPLETED", "FAILED", "CANCELLED"].includes(j.status)).length;

  return (
    <AppShell title="Dashboard">
      <div className="space-y-8">
        {/* Cinematic Hero with Live-Feeling Waveform Visualizer */}
        <div className="relative overflow-hidden rounded-2xl border border-borderSubtle bg-gradient-to-br from-brand-primary/25 via-elevated to-surface p-7 cherry-glow">
          <div className="relative z-10 flex flex-wrap items-center justify-between gap-6">
            <div className="max-w-xl">
              <div className="inline-flex items-center gap-1.5 rounded-full border border-brand-primary/50 bg-brand-primary/15 px-3 py-1 font-mono text-[11px] font-medium text-rose-200">
                <Flame className="h-3 w-3 text-brand-primary" /> AUTONOMOUS CUT ENGINE
              </div>
              <h2 className="mt-3 font-display text-3xl font-bold tracking-tight text-white">
                Turn raw clips into reference-matched cinema.
              </h2>
              <p className="mt-2 text-sm text-slate-300">
                Drop a reference video and your footage. LADO RANI maps scene rhythm, beats, and cuts—then renders a
                validated MP4.
              </p>
              <div className="mt-5 flex flex-wrap items-center gap-3">
                <Link
                  href="/projects/new"
                  className="inline-flex items-center gap-2 rounded-xl bg-brand-primary px-5 py-3 text-sm font-semibold text-white transition hover:bg-brand-hover active:scale-95 cherry-glow"
                >
                  <Plus className="h-4 w-4" />
                  Start New Cut
                </Link>
                <Link
                  href="/ai-workspace"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-black/40 px-4 py-3 text-sm font-medium text-white transition hover:border-white/35 hover:bg-black/60"
                >
                  <Sparkles className="h-4 w-4 text-brand-primary" />
                  Open AI Workspace
                </Link>
              </div>
            </div>

            {/* Animated Cherry-Red & White Audio/Beat Spectrum */}
            <div className="hidden items-end gap-1.5 rounded-2xl border border-white/10 bg-black/45 px-5 py-4 backdrop-blur-md lg:flex">
              {WAVE_BARS.map((h, i) => (
                <motion.div
                  key={i}
                  animate={{ height: [h * 0.45, h, h * 0.55, h * 0.9] }}
                  transition={{
                    duration: 1.4 + (i % 4) * 0.25,
                    repeat: Infinity,
                    repeatType: "mirror",
                    ease: "easeInOut",
                  }}
                  style={{ height: h }}
                  className={`w-2 rounded-full ${i % 3 === 0 ? "bg-white" : "bg-brand-primary"}`}
                />
              ))}
            </div>
          </div>
        </div>

        {/* Quick-Launch Creative Presets */}
        <div>
          <div className="mb-3 flex items-center gap-2">
            <Zap className="h-4 w-4 text-brand-primary" />
            <h3 className="font-display text-sm font-semibold uppercase tracking-wider text-slate-300">
              Quick-Launch Templates
            </h3>
          </div>
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {CREATIVE_PRESETS.map((preset) => (
              <Link
                key={preset.title}
                href={preset.href}
                className="group rounded-xl border border-borderSubtle bg-elevated p-5 transition-all hover:-translate-y-0.5 hover:border-brand-primary/70"
              >
                <div className="flex items-center justify-between">
                  <span className="rounded-md bg-brand-primary/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-300">
                    {preset.tag}
                  </span>
                  <ArrowRight className="h-4 w-4 text-slate-500 transition-transform group-hover:translate-x-1 group-hover:text-brand-primary" />
                </div>
                <div className="mt-3 font-display text-base font-bold text-white">{preset.title}</div>
                <p className="mt-1 text-xs text-slate-400">{preset.desc}</p>
              </Link>
            ))}
          </div>
        </div>

        {/* Studio Metrics */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          {[
            { label: "Total Projects", val: projects.length, sub: "Active workspace" },
            { label: "Rendered MP4s", val: completedJobs, sub: "Validated outputs" },
            { label: "Active Jobs", val: activeJobs, sub: "Background queue" },
          ].map((kpi) => (
            <motion.div
              key={kpi.label}
              whileHover={{ y: -2 }}
              className="rounded-xl border border-borderSubtle bg-elevated p-5 transition hover:border-brand-primary/50"
            >
              <div className="text-xs font-medium text-slate-400">{kpi.label}</div>
              <div className="mt-2 font-display text-3xl font-bold text-white">{kpi.val}</div>
              <div className="mt-1 font-mono text-[11px] text-brand-primary">{kpi.sub}</div>
            </motion.div>
          ))}
        </div>

        {error && (
          <div className="rounded-xl border border-rose-800/50 bg-rose-950/40 p-4 text-sm text-rose-300">{error}</div>
        )}

        {/* Recent Projects */}
        <div>
          <div className="mb-3 flex items-center justify-between">
            <h3 className="font-display text-lg font-semibold text-white">Recent Projects</h3>
            <Link href="/projects/new" className="text-xs font-medium text-brand-primary hover:underline">
              Create New →
            </Link>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {[1, 2, 3].map((i) => (
                <div key={i} className="h-44 animate-pulse rounded-xl border border-borderSubtle bg-elevated" />
              ))}
            </div>
          ) : projects.length === 0 ? (
            <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-borderSubtle bg-elevated/60 p-12 text-center">
              <Sparkles className="h-8 w-8 text-brand-primary" />
              <h4 className="mt-3 font-display text-base font-semibold text-white">No projects yet</h4>
              <p className="mt-1 max-w-md text-sm text-slate-400">
                Create your first project to upload a reference video, attach source clips, and launch an autonomous edit.
              </p>
              <Link
                href="/projects/new"
                className="mt-5 rounded-lg bg-brand-primary px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-hover"
              >
                Create First Project
              </Link>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              {projects.map((p) => (
                <motion.div
                  key={p.id}
                  whileHover={{ y: -3 }}
                  className="flex flex-col justify-between rounded-xl border border-borderSubtle bg-elevated p-5 transition hover:border-brand-primary/60"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <Film className="h-5 w-5 text-brand-primary" />
                      <StatusBadge status={p.status} />
                    </div>
                    <h4 className="mt-3 font-display text-base font-bold text-white">{p.name}</h4>
                    <p className="mt-1 line-clamp-2 text-xs text-slate-400">
                      {p.instructions || p.description || "Ready for autonomous editing."}
                    </p>
                  </div>
                  <div className="mt-4 flex items-center justify-between border-t border-borderSubtle pt-3">
                    <span className="font-mono text-[11px] text-slate-400">
                      {p.aspect_ratio} • {p.resolution}
                    </span>
                    <Link
                      href={`/timeline/${p.id}`}
                      className="inline-flex items-center gap-1 text-xs font-semibold text-white hover:text-brand-primary"
                    >
                      Open Timeline <ArrowRight className="h-3 w-3" />
                    </Link>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
