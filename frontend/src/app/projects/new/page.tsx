"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AnimatePresence, motion } from "framer-motion";
import { AlertCircle, Film, Sparkles, Upload, Wand2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ProjectSummary } from "@/lib/api";

const STYLE_CHIPS = [
  "Fast beat-synced cuts",
  "Moody cinematic grade",
  "Kinetic bottom captions",
  "Clean crossfade transitions",
];

export default function NewProjectPage() {
  const router = useRouter();
  const [name, setName] = useState("");
  const [instructions, setInstructions] = useState("");
  const [aspectRatio, setAspectRatio] = useState<"9:16" | "16:9" | "1:1">("9:16");
  const [resolution, setResolution] = useState<"720p" | "1080p" | "4k">("1080p");
  const [referenceFile, setReferenceFile] = useState<File | null>(null);
  const [referenceUrl, setReferenceUrl] = useState("");
  const [sourceFiles, setSourceFiles] = useState<FileList | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [fieldErrors, setFieldErrors] = useState<{ name?: string; media?: string }>({});

  function appendStyleChip(chip: string) {
    setInstructions((prev) => (prev.trim() ? `${prev.trim()}, ${chip.toLowerCase()}` : chip));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const errs: { name?: string; media?: string } = {};
    if (!name.trim()) {
      errs.name = "Give your project a title so it can be tracked in your studio.";
    }
    if (!sourceFiles || sourceFiles.length === 0) {
      errs.media = "Attach at least one source clip to build the edit.";
    }
    if (Object.keys(errs).length > 0) {
      setFieldErrors(errs);
      return;
    }

    setFieldErrors({});
    setSubmitting(true);
    setError(null);
    try {
      const project = await apiFetch<ProjectSummary>("/api/projects", {
        method: "POST",
        body: JSON.stringify({
          name: name.trim(),
          instructions,
          aspect_ratio: aspectRatio,
          resolution,
        }),
      });

      if (referenceFile) {
        const fd = new FormData();
        fd.append("file", referenceFile);
        await apiFetch(`/api/projects/${project.id}/reference/upload`, { method: "POST", body: fd });
      } else if (referenceUrl.trim()) {
        await apiFetch(`/api/projects/${project.id}/reference/url`, {
          method: "POST",
          body: JSON.stringify({ url: referenceUrl.trim() }),
        });
      }

      if (sourceFiles && sourceFiles.length > 0) {
        for (const f of Array.from(sourceFiles)) {
          const fd = new FormData();
          fd.append("file", f);
          fd.append("asset_type", "source_clip");
          await apiFetch(`/api/projects/${project.id}/media`, { method: "POST", body: fd });
        }
      }

      await apiFetch("/api/jobs/recreation", {
        method: "POST",
        body: JSON.stringify({
          project_id: project.id,
          instructions,
          export_config: {
            format: "mp4",
            codec: "h264",
            resolution,
            aspect_ratio: aspectRatio,
            fps: 30,
          },
        }),
      });

      router.push(`/timeline/${project.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell title="New Project">
      <form
        noValidate
        onSubmit={handleSubmit}
        className="mx-auto max-w-3xl space-y-6 rounded-2xl border border-borderSubtle bg-elevated p-8 shadow-2xl"
      >
        <div>
          <h2 className="font-display text-xl font-bold text-white">Create Video Project</h2>
          <p className="mt-1 text-sm text-slate-400">
            Provide a reference video, attach your raw clips, and pick your editing direction.
          </p>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-xl border border-rose-700/60 bg-rose-950/50 p-3 text-sm text-rose-200">
            <AlertCircle className="h-4 w-4 shrink-0 text-brand-primary" />
            <span>{error}</span>
          </div>
        )}

        <div className="space-y-5">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-300">Project Name</label>
            <input
              value={name}
              onChange={(e) => {
                setName(e.target.value);
                if (fieldErrors.name) setFieldErrors((f) => ({ ...f, name: undefined }));
              }}
              placeholder="Cherry Night Drive — 9:16 Reel"
              className={`w-full rounded-xl border bg-surface px-4 py-3 text-sm text-white transition focus:outline-none ${
                fieldErrors.name
                  ? "border-brand-primary ring-2 ring-brand-primary/30"
                  : "border-borderSubtle focus:border-brand-primary"
              }`}
            />
            <AnimatePresence>
              {fieldErrors.name && (
                <motion.div
                  initial={{ opacity: 0, y: -4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -4 }}
                  className="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-brand-primary/40 bg-brand-primary/15 px-3 py-1.5 text-xs font-medium text-rose-200"
                >
                  <AlertCircle className="h-3.5 w-3.5 text-brand-primary" />
                  {fieldErrors.name}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-300">Aspect Ratio</label>
              <select
                value={aspectRatio}
                onChange={(e) => setAspectRatio(e.target.value as "9:16" | "16:9" | "1:1")}
                className="w-full rounded-xl border border-borderSubtle bg-surface px-3 py-2.5 text-sm text-white"
              >
                <option value="9:16">9:16 Vertical (Reels / Shorts)</option>
                <option value="16:9">16:9 Widescreen</option>
                <option value="1:1">1:1 Square</option>
              </select>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-300">Target Resolution</label>
              <select
                value={resolution}
                onChange={(e) => setResolution(e.target.value as "720p" | "1080p" | "4k")}
                className="w-full rounded-xl border border-borderSubtle bg-surface px-3 py-2.5 text-sm text-white"
              >
                <option value="720p">720p HD</option>
                <option value="1080p">1080p Full HD</option>
                <option value="4k">4K Ultra HD</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <div className="rounded-xl border border-borderSubtle bg-surface p-4 transition hover:border-brand-primary/40">
              <label className="mb-2 flex items-center gap-2 text-xs font-semibold text-white">
                <Upload className="h-4 w-4 text-brand-primary" /> Reference Video Upload
              </label>
              <input
                type="file"
                accept="video/*"
                onChange={(e) => setReferenceFile(e.target.files?.[0] || null)}
                className="w-full text-xs text-slate-400"
              />
              {referenceFile && (
                <div className="mt-2 inline-flex items-center gap-1 rounded-md bg-white/10 px-2 py-0.5 font-mono text-[11px] text-white">
                  <Film className="h-3 w-3 text-brand-primary" /> {referenceFile.name}
                </div>
              )}
            </div>
            <div className="rounded-xl border border-borderSubtle bg-surface p-4 transition hover:border-brand-primary/40">
              <label className="mb-2 block text-xs font-semibold text-white">Or Authorized Reference URL</label>
              <input
                value={referenceUrl}
                onChange={(e) => setReferenceUrl(e.target.value)}
                placeholder="https://example.com/reference.mp4"
                className="w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-xs text-white focus:border-brand-primary focus:outline-none"
              />
            </div>
          </div>

          <div
            className={`rounded-xl border bg-surface p-4 transition ${
              fieldErrors.media ? "border-brand-primary ring-2 ring-brand-primary/30" : "border-borderSubtle"
            }`}
          >
            <label className="mb-2 flex items-center gap-2 text-xs font-semibold text-white">
              <Upload className="h-4 w-4 text-brand-primary" /> Source Footage Clips (Multiple)
            </label>
            <input
              type="file"
              multiple
              accept="video/*,audio/*"
              onChange={(e) => {
                setSourceFiles(e.target.files);
                if (fieldErrors.media) setFieldErrors((f) => ({ ...f, media: undefined }));
              }}
              className="w-full text-xs text-slate-400"
            />
            {sourceFiles && sourceFiles.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5">
                {Array.from(sourceFiles).map((f) => (
                  <span key={f.name} className="rounded-md bg-white/10 px-2 py-0.5 font-mono text-[11px] text-white">
                    {f.name}
                  </span>
                ))}
              </div>
            )}
            <AnimatePresence>
              {fieldErrors.media && (
                <motion.div
                  initial={{ opacity: 0, y: -4 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -4 }}
                  className="mt-2 inline-flex items-center gap-1.5 rounded-lg border border-brand-primary/40 bg-brand-primary/15 px-3 py-1.5 text-xs font-medium text-rose-200"
                >
                  <AlertCircle className="h-3.5 w-3.5 text-brand-primary" />
                  {fieldErrors.media}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          <div>
            <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
              <label className="text-xs font-semibold text-slate-300">Editing Requirements</label>
              <div className="flex flex-wrap gap-1.5">
                {STYLE_CHIPS.map((chip) => (
                  <button
                    key={chip}
                    type="button"
                    onClick={() => appendStyleChip(chip)}
                    className="inline-flex items-center gap-1 rounded-full border border-borderSubtle bg-surface px-2.5 py-1 text-[11px] text-slate-300 transition hover:border-brand-primary hover:text-white"
                  >
                    <Wand2 className="h-3 w-3 text-brand-primary" /> {chip}
                  </button>
                ))}
              </div>
            </div>
            <textarea
              rows={4}
              value={instructions}
              onChange={(e) => setInstructions(e.target.value)}
              placeholder="Match the fast cuts of the reference video, keep energetic clips, and render 9:16 1080p MP4."
              className="w-full rounded-xl border border-borderSubtle bg-surface px-4 py-3 text-sm text-white focus:border-brand-primary focus:outline-none"
            />
          </div>
        </div>

        <button
          disabled={submitting}
          type="submit"
          className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-brand-primary px-6 py-3.5 text-sm font-semibold text-white transition hover:bg-brand-hover active:scale-[0.99] disabled:opacity-60 cherry-glow"
        >
          <Sparkles className="h-4 w-4" />
          {submitting ? "Creating Project & Starting Pipeline..." : "Create Project & Start Rendering"}
        </button>
      </form>
    </AppShell>
  );
}
