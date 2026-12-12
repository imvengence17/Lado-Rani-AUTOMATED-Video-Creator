"use client";

import { useEffect, useState } from "react";
import { Sparkles } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ProjectSummary } from "@/lib/api";

export default function AIWorkspacePage() {
  const [projects, setProjects] = useState<ProjectSummary[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [planJson, setPlanJson] = useState<string>("");
  const [statusMsg, setStatusMsg] = useState<string>("");

  useEffect(() => {
    apiFetch<ProjectSummary[]>("/api/projects").then((list) => {
      setProjects(list);
      if (list.length > 0) setSelectedId(list[0].id);
    }).catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    apiFetch<{ plan: unknown }>(`/api/projects/${selectedId}/editing-plan`)
      .then((res) => setPlanJson(JSON.stringify(res.plan, null, 2)))
      .catch(() => setPlanJson("No editing plan generated yet for this project."));
  }, [selectedId]);

  async function savePlan() {
    if (!selectedId) return;
    try {
      const parsed = JSON.parse(planJson);
      await apiFetch(`/api/projects/${selectedId}/editing-plan`, {
        method: "PUT",
        body: JSON.stringify(parsed),
      });
      setStatusMsg("Editing plan validated and saved.");
    } catch (e) {
      setStatusMsg(e instanceof Error ? e.message : "Invalid JSON or schema error.");
    }
  }

  return (
    <AppShell title="AI Workspace">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="space-y-4 rounded-xl border border-borderSubtle bg-elevated p-5">
          <div className="flex items-center gap-2 font-display text-base font-bold text-white">
            <Sparkles className="h-4 w-4 text-brand-primary" /> Autonomous Planner
          </div>
          <label className="block text-xs text-slate-400">Select Project</label>
          <select
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full rounded-lg border border-borderSubtle bg-surface px-3 py-2 text-sm text-white"
          >
            {projects.map((p) => (
              <option key={p.id} value={p.id}>{p.name}</option>
            ))}
          </select>
          <p className="text-xs text-slate-400">
            Review and modify the validated EditingPlan JSON before rendering.
          </p>
          <button
            onClick={savePlan}
            className="w-full rounded-lg bg-brand-primary px-4 py-2 text-xs font-semibold text-white transition hover:bg-brand-hover"
          >
            Validate & Save Editing Plan
          </button>
          {statusMsg && <div className="font-mono text-xs text-rose-300">{statusMsg}</div>}
        </div>

        <div className="rounded-xl border border-borderSubtle bg-elevated p-5 lg:col-span-2">
          <div className="mb-2 font-mono text-xs text-brand-primary">EditingPlanSchema (JSON)</div>
          <textarea
            value={planJson}
            onChange={(e) => setPlanJson(e.target.value)}
            rows={22}
            className="w-full rounded-lg border border-borderSubtle bg-canvas p-4 font-mono text-xs text-slate-200 focus:border-brand-primary focus:outline-none"
          />
        </div>
      </div>
    </AppShell>
  );
}
