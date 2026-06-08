"use client";

import { useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy, FileJson } from "lucide-react";

interface Endpoint {
  method: string;
  path: string;
  summary?: string;
}

interface OpenApiData {
  source: string;
  title?: string;
  spec: any;
  endpoints: Endpoint[];
  error?: string;
}

const METHOD_COLOR: Record<string, string> = {
  GET: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  POST: "text-cyan-400 border-cyan-500/40 bg-cyan-500/10",
  PUT: "text-amber-400 border-amber-500/40 bg-amber-500/10",
  PATCH: "text-violet-400 border-violet-500/40 bg-violet-500/10",
  DELETE: "text-red-400 border-red-500/40 bg-red-500/10",
};

export default function OpenApiCard({ data }: { data: OpenApiData }) {
  const [showSpec, setShowSpec] = useState(false);
  const [copied, setCopied] = useState(false);
  const specText = JSON.stringify(data.spec, null, 2);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(specText);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard not available */
    }
  };

  if (data.error) {
    return (
      <div className="rounded-xl border border-border bg-panel2 p-4">
        <div className="flex items-center gap-2">
          <FileJson className="h-5 w-5 text-accent" />
          <h3 className="font-semibold text-gray-100">OpenAPI Spec</h3>
        </div>
        <p className="mt-2 text-sm text-amber-400">{data.error}</p>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <FileJson className="h-5 w-5 text-accent" />
        <h3 className="font-semibold text-gray-100">
          OpenAPI — {data.title || "API"}
        </h3>
        <span className="rounded-full bg-panel px-2 py-0.5 text-[10px] text-gray-400">
          {data.source}
        </span>
        <span className="ml-auto text-xs text-gray-500">
          {data.endpoints.length} endpoints
        </span>
      </div>

      <div className="mt-3 space-y-1.5">
        {data.endpoints.slice(0, 30).map((e, i) => (
          <div
            key={i}
            className="flex items-center gap-2 rounded-lg border border-border bg-bg px-2.5 py-1.5"
          >
            <span
              className={`w-16 shrink-0 rounded border px-1.5 py-0.5 text-center text-[10px] font-semibold ${
                METHOD_COLOR[e.method] || "text-gray-400 border-gray-500/40 bg-gray-500/10"
              }`}
            >
              {e.method}
            </span>
            <span className="font-mono text-xs text-gray-200">{e.path}</span>
            {e.summary && (
              <span className="ml-auto truncate text-xs text-gray-500">{e.summary}</span>
            )}
          </div>
        ))}
      </div>

      <div className="mt-3 flex items-center gap-3">
        <button
          onClick={() => setShowSpec((s) => !s)}
          className="flex items-center gap-1 text-xs text-gray-400 hover:text-gray-200"
        >
          {showSpec ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
          Raw spec (JSON)
        </button>
        <button
          onClick={copy}
          className="flex items-center gap-1 text-xs text-accent2 hover:text-cyan-300"
        >
          {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
          {copied ? "Copied" : "Copy"}
        </button>
      </div>
      {showSpec && (
        <pre className="mt-2 max-h-80 overflow-auto rounded-lg border border-border bg-bg p-3 font-mono text-[11px] leading-relaxed text-gray-400">
          {specText}
        </pre>
      )}
    </div>
  );
}
