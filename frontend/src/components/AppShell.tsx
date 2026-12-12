"use client";

import { useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { motion } from "framer-motion";
import {
  Download,
  Film,
  LayoutDashboard,
  Plug,
  Plus,
  Settings,
  SlidersHorizontal,
  Sparkles,
} from "lucide-react";
import { TopLoader } from "@/components/TopLoader";
import { LegalConsent } from "@/components/LegalConsent";

const LEFT_DOCK = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/ai-workspace", label: "AI Workspace", icon: Sparkles },
  { href: "/timeline/latest", label: "Timeline Editor", icon: SlidersHorizontal },
];

const RIGHT_DOCK = [
  { href: "/media", label: "Media Library", icon: Film },
  { href: "/exports", label: "Export Center", icon: Download },
  { href: "/mcp", label: "MCP Integrations", icon: Plug },
];

export function AppShell({ title, children }: { title: string; children: React.ReactNode }) {
  const pathname = usePathname();
  const [legalTab, setLegalTab] = useState<"privacy" | "terms" | "cookies" | null>(null);

  const isActive = (href: string) =>
    pathname === href || (href !== "/" && pathname.startsWith(href.split("/latest")[0]));

  return (
    <div className="flex min-h-screen flex-col bg-canvas text-white">
      <TopLoader />

      <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-borderSubtle bg-elevated/85 px-6 backdrop-blur-md">
        <div className="flex items-center gap-6">
          <Link href="/" className="font-display text-xl font-bold tracking-tight text-white">
            LADO RANI
          </Link>
          <span className="h-4 w-px bg-borderSubtle" />
          <h1 className="font-display text-base font-semibold text-slate-200">{title}</h1>
        </div>

        <div className="flex items-center gap-4">
          <div className="hidden items-center gap-3 text-[11px] text-slate-500 sm:flex">
            <button onClick={() => setLegalTab("privacy")} className="hover:text-white">
              Privacy
            </button>
            <button onClick={() => setLegalTab("terms")} className="hover:text-white">
              Terms
            </button>
            <button onClick={() => setLegalTab("cookies")} className="hover:text-white">
              Cookies
            </button>
          </div>
          <Link
            href="/settings"
            aria-label="General Settings"
            title="General Settings"
            className={`flex items-center gap-2 rounded-lg border px-3 py-1.5 text-xs font-medium transition ${
              isActive("/settings")
                ? "border-brand-primary bg-brand-primary/15 text-white"
                : "border-borderSubtle bg-surface text-slate-300 hover:border-brand-primary/50 hover:text-white"
            }`}
          >
            <Settings className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Settings</span>
          </Link>
        </div>
      </header>

      <motion.main
        key={pathname}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.2 }}
        className="mx-auto w-full max-w-7xl flex-1 px-6 pb-28 pt-6"
      >
        {children}
      </motion.main>

      {/* Bottom Navigation Dock */}
      <nav
        aria-label="Studio Dock"
        className="fixed bottom-4 left-1/2 z-40 flex -translate-x-1/2 items-center gap-1.5 rounded-2xl border border-borderSubtle bg-elevated/90 px-3 py-2 shadow-2xl backdrop-blur-xl"
      >
        {LEFT_DOCK.map((item) => {
          const Icon = item.icon;
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              title={item.label}
              className={`group flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition-all ${
                active
                  ? "bg-brand-primary/20 text-white border border-brand-primary/60"
                  : "text-slate-400 hover:bg-hover hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 transition-transform group-hover:scale-110 ${active ? "text-brand-primary" : ""}`} />
              <span className="hidden lg:inline">{item.label}</span>
            </Link>
          );
        })}

        {/* Center Prominent Cherry-Red + Button */}
        <Link
          href="/projects/new"
          aria-label="New Project"
          title="New Project"
          className="mx-1.5 flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-brand-primary text-white shadow-lg transition-all hover:scale-105 hover:bg-brand-hover active:scale-95 cherry-glow"
        >
          <Plus className="h-6 w-6 shrink-0 stroke-[2.5]" />
        </Link>

        {RIGHT_DOCK.map((item) => {
          const Icon = item.icon;
          const active = isActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              title={item.label}
              className={`group flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-medium transition-all ${
                active
                  ? "bg-brand-primary/20 text-white border border-brand-primary/60"
                  : "text-slate-400 hover:bg-hover hover:text-white"
              }`}
            >
              <Icon className={`h-4 w-4 transition-transform group-hover:scale-110 ${active ? "text-brand-primary" : ""}`} />
              <span className="hidden lg:inline">{item.label}</span>
            </Link>
          );
        })}
      </nav>

      <LegalConsent openTab={legalTab} onCloseTab={() => setLegalTab(null)} />
    </div>
  );
}
