"use client";

import { useEffect, useState } from "react";
import { ShieldCheck, X } from "lucide-react";

type DocTab = "privacy" | "terms" | "cookies";

interface ConsentState {
  decided: boolean;
  necessaryOnly: boolean;
  analytics: boolean;
}

const CONSENT_KEY = "ladorani_consent_v1";

export function LegalConsent({
  openTab,
  onCloseTab,
}: {
  openTab: DocTab | null;
  onCloseTab: () => void;
}) {
  const [showBanner, setShowBanner] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(CONSENT_KEY);
      if (!raw) setShowBanner(true);
    } catch {
      setShowBanner(true);
    }
  }, []);

  function saveChoice(analytics: boolean) {
    const state: ConsentState = { decided: true, necessaryOnly: true, analytics };
    try {
      localStorage.setItem(CONSENT_KEY, JSON.stringify(state));
    } catch {
      // ignore storage restrictions
    }
    setShowBanner(false);
    onCloseTab();
  }

  return (
    <>
      {showBanner && (
        <div className="fixed bottom-24 right-4 z-40 max-w-md rounded-2xl border border-borderSubtle bg-elevated/95 p-4 shadow-2xl backdrop-blur-md">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-brand-primary" />
            <div className="text-xs text-slate-300">
              <p className="font-semibold text-white">Your Privacy & Data Control</p>
              <p className="mt-1 text-slate-400">
                LADO RANI stores only strictly necessary local session preferences. You can accept necessary-only
                storage or decline optional analytics at any time.
              </p>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                <button
                  onClick={() => saveChoice(true)}
                  className="rounded-lg bg-brand-primary px-3 py-1.5 font-semibold text-white transition hover:bg-brand-hover"
                >
                  Accept Necessary
                </button>
                <button
                  onClick={() => saveChoice(false)}
                  className="rounded-lg border border-borderSubtle bg-surface px-3 py-1.5 font-semibold text-slate-200 transition hover:bg-hover"
                >
                  Decline Optional
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {openTab && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm">
          <div className="max-h-[85vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-borderSubtle bg-elevated p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between border-b border-borderSubtle pb-3">
              <h3 className="font-display text-lg font-bold text-white">
                {openTab === "privacy" && "Privacy Policy"}
                {openTab === "terms" && "Terms & Conditions"}
                {openTab === "cookies" && "Cookie Policy"}
              </h3>
              <button
                onClick={onCloseTab}
                className="rounded-lg p-1 text-slate-400 hover:bg-surface hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {openTab === "privacy" && (
              <div className="space-y-3 text-xs leading-relaxed text-slate-300">
                <p>
                  LADO RANI processes only the project metadata, uploaded media files, and editing instructions you
                  explicitly submit to run your video editing workflows.
                </p>
                <p>
                  AI provider credentials configured in AI Providers are encrypted on the server and are never
                  exposed in browser JavaScript. No third-party advertising trackers are used.
                </p>
              </div>
            )}

            {openTab === "terms" && (
              <div className="space-y-3 text-xs leading-relaxed text-slate-300">
                <p>
                  You retain ownership of all source clips and rendered outputs you create. Only upload or reference
                  media for which you hold the necessary rights and permissions.
                </p>
                <p>
                  LADO RANI is provided as-is for local and self-hosted video production workflows.
                </p>
              </div>
            )}

            {openTab === "cookies" && (
              <div className="space-y-3 text-xs leading-relaxed text-slate-300">
                <p>
                  Only strictly necessary local storage entries (such as your consent preference) are used to keep the
                  studio functional. Optional tracking cookies are disabled by default.
                </p>
              </div>
            )}

            <div className="mt-6 flex justify-end gap-2 border-t border-borderSubtle pt-4">
              <button
                onClick={() => saveChoice(false)}
                className="rounded-lg border border-borderSubtle px-3 py-1.5 text-xs font-semibold text-slate-300 hover:bg-surface"
              >
                Decline Optional
              </button>
              <button
                onClick={() => saveChoice(true)}
                className="rounded-lg bg-brand-primary px-4 py-1.5 text-xs font-semibold text-white hover:bg-brand-hover"
              >
                Accept Necessary
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
