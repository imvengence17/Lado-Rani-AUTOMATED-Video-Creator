"use client";

import { useEffect, useState } from "react";
import { Plug } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch } from "@/lib/api";

export default function MCPIntegrationsPage() {
  const [data, setData] = useState<{ status: string; primary_command: string; tools: string[] } | null>(null);

  useEffect(() => {
    apiFetch<{ status: string; primary_command: string; tools: string[] }>("/api/mcp/status")
      .then(setData)
      .catch(() => {});
  }, []);

  return (
    <AppShell title="MCP Integrations">
      <div className="space-y-6 rounded-2xl border border-borderSubtle bg-elevated p-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <Plug className="h-5 w-5 text-brand-primary" />
            <div>
              <h2 className="font-display text-lg font-bold text-white">LADO RANI MCP Server & /recreatelado</h2>
              <p className="text-xs text-slate-400">Universal remote control for Antigravity, Claude, Cursor, and Gemini agents.</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="rounded-full border border-brand-primary/50 bg-brand-primary/15 px-3 py-1 font-mono text-[11px] font-medium text-rose-200">
              {data?.primary_command || "/recreatelado"}
            </span>
            <StatusBadge status={data?.status || "READY"} />
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3">
          {(data?.tools || []).map((t) => (
            <div key={t} className="rounded-lg border border-borderSubtle bg-surface px-3 py-2 font-mono text-xs text-white">
              {t}
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
