"use client";

import { Activity, AlertTriangle, Gauge } from "lucide-react";

interface Problem {
  id: string;
  title: string;
  severity: string;
  status: string;
  impact: string;
  started: string;
}

interface DynatraceData {
  is_mock: boolean;
  service: string;
  health: string;
  metrics: Record<string, number>;
  problems: Problem[];
  dependencies: string[];
}

const HEALTH_COLOR: Record<string, string> = {
  HEALTHY: "text-emerald-400 bg-emerald-500/10 border-emerald-500/40",
  MONITORED: "text-emerald-400 bg-emerald-500/10 border-emerald-500/40",
  DEGRADED: "text-amber-400 bg-amber-500/10 border-amber-500/40",
  UNHEALTHY: "text-red-400 bg-red-500/10 border-red-500/40",
  UNKNOWN: "text-gray-400 bg-gray-500/10 border-gray-500/40",
};

const METRIC_LABELS: Record<string, string> = {
  response_time_p95_ms: "p95 (ms)",
  failure_rate_pct: "Failure %",
  requests_per_min: "Req/min",
  cpu_pct: "CPU %",
  memory_pct: "Mem %",
};

export default function DynatraceCard({ data }: { data: DynatraceData }) {
  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <Activity className="h-5 w-5 text-accent2" />
        <h3 className="font-semibold text-gray-100">Dynatrace</h3>
        {data.is_mock && (
          <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] uppercase tracking-wide text-amber-400">
            mock
          </span>
        )}
        <span
          className={`ml-auto rounded-full border px-2 py-0.5 text-xs ${
            HEALTH_COLOR[data.health] || HEALTH_COLOR.UNKNOWN
          }`}
        >
          {data.health}
        </span>
      </div>
      <p className="mt-1 text-sm text-gray-400">{data.service}</p>

      {Object.keys(data.metrics || {}).length > 0 && (
        <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
          {Object.entries(data.metrics).map(([k, v]) => (
            <div key={k} className="rounded-lg border border-border bg-bg p-2.5">
              <div className="flex items-center gap-1 text-[11px] text-gray-500">
                <Gauge className="h-3 w-3" />
                {METRIC_LABELS[k] || k}
              </div>
              <div className="mt-0.5 text-lg font-semibold text-gray-100">{v}</div>
            </div>
          ))}
        </div>
      )}

      {data.problems?.length > 0 && (
        <div className="mt-3 space-y-2">
          {data.problems.map((p) => (
            <div
              key={p.id}
              className="rounded-lg border border-amber-500/30 bg-amber-500/5 p-2.5"
            >
              <div className="flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 text-amber-400" />
                <span className="text-sm font-medium text-gray-200">{p.title}</span>
              </div>
              <div className="mt-1 flex flex-wrap gap-2 text-[11px] text-gray-500">
                <span>{p.id}</span>
                <span>· {p.severity}</span>
                <span>· {p.status}</span>
                <span>· {p.started}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {data.dependencies?.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {data.dependencies.map((d) => (
            <span
              key={d}
              className="rounded-md border border-border bg-panel px-2 py-0.5 text-xs text-gray-400"
            >
              {d}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}
