"use client";

import { Search, Terminal } from "lucide-react";

interface LogEntry {
  time: string;
  level: string;
  service: string;
  host: string;
  correlation_id: string;
  message: string;
}

interface SplunkData {
  is_mock: boolean;
  correlation_id: string;
  index: string;
  query: string;
  count: number;
  entries: LogEntry[];
}

const LEVEL_COLOR: Record<string, string> = {
  ERROR: "text-red-400 border-red-500/40 bg-red-500/10",
  WARN: "text-amber-400 border-amber-500/40 bg-amber-500/10",
  INFO: "text-cyan-400 border-cyan-500/40 bg-cyan-500/10",
  DEBUG: "text-gray-400 border-gray-500/40 bg-gray-500/10",
};

export default function LogViewer({ data }: { data: SplunkData }) {
  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <Terminal className="h-5 w-5 text-accent2" />
        <h3 className="font-semibold text-gray-100">Splunk Logs</h3>
        {data.is_mock && (
          <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] uppercase tracking-wide text-amber-400">
            mock
          </span>
        )}
        <span className="ml-auto text-xs text-gray-500">{data.count} events</span>
      </div>

      <div className="mt-2 flex items-center gap-2 rounded-lg border border-border bg-bg px-3 py-1.5 font-mono text-xs text-gray-400">
        <Search className="h-3.5 w-3.5 text-gray-600" />
        {data.query}
      </div>

      <div className="mt-3 space-y-1.5">
        {data.entries.map((e, i) => (
          <div
            key={i}
            className="rounded-lg border border-border bg-bg p-2.5 font-mono text-xs"
          >
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-gray-500">{e.time}</span>
              <span
                className={`rounded border px-1.5 py-0.5 text-[10px] font-semibold ${
                  LEVEL_COLOR[e.level] || LEVEL_COLOR.DEBUG
                }`}
              >
                {e.level}
              </span>
              <span className="text-violet-300">{e.service}</span>
              <span className="text-gray-600">{e.host}</span>
            </div>
            <p className="mt-1 text-gray-300">{e.message}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
