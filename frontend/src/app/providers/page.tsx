"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { AIProviderItem, apiFetch } from "@/lib/api";

export default function AIProviderSettingsPage() {
  const [providers, setProviders] = useState<AIProviderItem[]>([]);
  const [name, setName] = useState("openai");
  const [displayName, setDisplayName] = useState("OpenAI");
  const [model, setModel] = useState("gpt-4o");
  const [apiKey, setApiKey] = useState("");
  const [msg, setMsg] = useState("");

  function load() {
    apiFetch<AIProviderItem[]>("/api/providers").then(setProviders).catch(() => {});
  }

  useEffect(() => {
    load();
  }, []);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setMsg("");
    await apiFetch("/api/providers", {
      method: "POST",
      body: JSON.stringify({
        name,
        display_name: displayName,
        default_model: model,
        api_key: apiKey || undefined,
        is_default: true,
      }),
    });
    setApiKey("");
    setMsg("Provider encrypted and saved.");
    load();
  }

  async function testProvider(id: string) {
    const res = await apiFetch<{ connected: boolean; message: string }>(`/api/providers/${id}/test`, { method: "POST" });
    setMsg(`${res.connected ? "Connected" : "Failed"}: ${res.message}`);
    load();
  }

  return (
    <AppShell title="AI Providers">
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <form onSubmit={handleSave} className="space-y-4 rounded-xl border border-borderSubtle bg-elevated p-6">
          <h2 className="font-display text-lg font-bold text-white">Configure AI Provider</h2>
          <select value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-borderSubtle bg-surface px-3 py-2 text-sm text-white">
            <option value="openai">OpenAI</option>
            <option value="anthropic">Anthropic Claude</option>
            <option value="gemini">Google Gemini</option>
            <option value="openrouter">OpenRouter</option>
            <option value="ollama">Ollama (Local)</option>
            <option value="openai_compatible">OpenAI-Compatible</option>
          </select>
          <input value={displayName} onChange={(e) => setDisplayName(e.target.value)} placeholder="Display Name" className="w-full rounded-lg border border-borderSubtle bg-surface px-3 py-2 text-sm text-white" />
          <input value={model} onChange={(e) => setModel(e.target.value)} placeholder="Default Model" className="w-full rounded-lg border border-borderSubtle bg-surface px-3 py-2 text-sm text-white" />
          <input type="password" value={apiKey} onChange={(e) => setApiKey(e.target.value)} placeholder="API Key (stored encrypted on server)" className="w-full rounded-lg border border-borderSubtle bg-surface px-3 py-2 text-sm text-white" />
          <button type="submit" className="rounded-lg bg-brand-primary px-4 py-2 text-xs font-semibold text-white hover:bg-brand-hover">Save Provider</button>
          {msg && <div className="font-mono text-xs text-rose-300">{msg}</div>}
        </form>

        <div className="space-y-3 rounded-xl border border-borderSubtle bg-elevated p-6">
          <h2 className="font-display text-lg font-bold text-white">Configured Providers</h2>
          {providers.length === 0 ? (
            <p className="text-xs text-slate-400">No external providers saved yet. Local deterministic mode is active.</p>
          ) : (
            providers.map((p) => (
              <div key={p.id} className="flex items-center justify-between rounded-lg border border-borderSubtle bg-surface p-3">
                <div>
                  <div className="text-sm font-semibold text-white">{p.display_name}</div>
                  <div className="font-mono text-xs text-slate-400">{p.default_model} • {p.masked_api_key || "no key"}</div>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge status={p.last_test_status} />
                  <button onClick={() => testProvider(p.id)} className="rounded-md border border-borderSubtle px-2.5 py-1 text-xs text-white hover:bg-hover">Test</button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </AppShell>
  );
}
