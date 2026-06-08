"use client";

import { X } from "lucide-react";
import { HealthInfo } from "@/lib/types";

export default function SettingsPanel({
  open,
  onClose,
  health,
  splunkIndex,
  onSplunkIndexChange,
}: {
  open: boolean;
  onClose: () => void;
  health: HealthInfo | null;
  splunkIndex: string;
  onSplunkIndexChange: (v: string) => void;
}) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50" onClick={onClose}>
      <div
        className="h-full w-96 overflow-y-auto border-l border-border bg-panel2 p-5"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-100">Settings</h2>
          <button onClick={onClose} className="text-gray-500 hover:text-gray-200">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="mt-5">
          <label className="text-xs uppercase tracking-wide text-gray-500">
            Default Splunk index
          </label>
          <input
            value={splunkIndex}
            onChange={(e) => onSplunkIndexChange(e.target.value)}
            placeholder="e.g. app_prod"
            className="mt-1.5 w-full rounded-lg border border-border bg-bg px-3 py-2 text-sm text-gray-200 outline-none focus:border-accent/60"
          />
          <p className="mt-1 text-[11px] text-gray-600">
            Used when you provide a correlation ID without specifying an index.
          </p>
        </div>

        <div className="mt-6">
          <p className="text-xs uppercase tracking-wide text-gray-500">Connection status</p>
          <div className="mt-2 space-y-2">
            <Row
              label="OpenAI"
              value={health?.openai_configured ? "Connected" : "No API key"}
              ok={!!health?.openai_configured}
            />
            {health &&
              Object.entries(health.integrations).map(([k, v]) => (
                <Row key={k} label={k} value={v} ok={v === "real"} />
              ))}
          </div>
        </div>

        <div className="mt-6 rounded-lg border border-border bg-bg p-3 text-xs leading-relaxed text-gray-400">
          <p className="font-medium text-gray-300">Wiring real integrations</p>
          <p className="mt-1">
            Integrations run in <span className="text-amber-400">mock</span> mode by default.
            To use live data, set <code className="text-accent2">USE_MOCKS=false</code> and add
            the relevant credentials (Confluence, Splunk, Dynatrace) to your backend{" "}
            <code className="text-accent2">.env</code>, then restart the backend.
          </p>
        </div>
      </div>
    </div>
  );
}

function Row({ label, value, ok }: { label: string; value: string; ok: boolean }) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-border bg-bg px-3 py-2">
      <span className="text-sm capitalize text-gray-300">{label}</span>
      <span className={`text-xs ${ok ? "text-emerald-400" : "text-amber-400"}`}>{value}</span>
    </div>
  );
}
