"use client";

import { useState } from "react";
import { ChevronDown, ChevronRight, FolderGit2, Layers, Package } from "lucide-react";
import { RepoCardData } from "@/lib/types";

export default function RepoCard({ data, tree }: { data: RepoCardData; tree?: string[] }) {
  const [showTree, setShowTree] = useState(false);
  const langEntries = Object.entries(data.languages || {});
  const total = langEntries.reduce((a, [, n]) => a + n, 0) || 1;

  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <FolderGit2 className="h-5 w-5 text-accent" />
        <h3 className="font-semibold text-gray-100">{data.name}</h3>
        <span className="ml-auto rounded-full bg-accent/15 px-2 py-0.5 text-xs text-accent2">
          {data.primary_language}
        </span>
      </div>
      <a
        href={data.url}
        target="_blank"
        rel="noreferrer"
        className="mt-1 block truncate text-xs text-gray-500 hover:text-accent2"
      >
        {data.url}
      </a>

      {langEntries.length > 0 && (
        <div className="mt-3">
          <div className="flex h-2 overflow-hidden rounded-full bg-bg">
            {langEntries.slice(0, 6).map(([lang, n], i) => (
              <div
                key={lang}
                title={`${lang}: ${n} files`}
                style={{ width: `${(n / total) * 100}%` }}
                className={[
                  "h-full",
                  "bg-indigo-500",
                  "bg-cyan-500",
                  "bg-emerald-500",
                  "bg-amber-500",
                  "bg-rose-500",
                  "bg-violet-500",
                ][i % 6]}
              />
            ))}
          </div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs text-gray-400">
            {langEntries.slice(0, 6).map(([lang, n]) => (
              <span key={lang}>
                {lang} <span className="text-gray-600">{n}</span>
              </span>
            ))}
          </div>
        </div>
      )}

      {data.frameworks?.length > 0 && (
        <div className="mt-3 flex items-center gap-2">
          <Layers className="h-4 w-4 text-gray-500" />
          <div className="flex flex-wrap gap-1.5">
            {data.frameworks.map((f) => (
              <span
                key={f}
                className="rounded-md border border-border bg-panel px-2 py-0.5 text-xs text-gray-300"
              >
                {f}
              </span>
            ))}
          </div>
        </div>
      )}

      {Object.keys(data.dependencies || {}).length > 0 && (
        <div className="mt-3 flex items-start gap-2">
          <Package className="mt-0.5 h-4 w-4 text-gray-500" />
          <div className="text-xs text-gray-400">
            {Object.entries(data.dependencies).map(([mgr, deps]) => (
              <div key={mgr}>
                <span className="text-gray-500">{mgr}:</span>{" "}
                {(deps as string[]).slice(0, 10).join(", ")}
                {(deps as string[]).length > 10 ? " …" : ""}
              </div>
            ))}
          </div>
        </div>
      )}

      {tree && tree.length > 0 && (
        <div className="mt-3">
          <button
            onClick={() => setShowTree((s) => !s)}
            className="flex items-center gap-1 text-xs text-gray-400 hover:text-gray-200"
          >
            {showTree ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            File structure
          </button>
          {showTree && (
            <pre className="mt-2 max-h-64 overflow-auto rounded-lg border border-border bg-bg p-3 font-mono text-[11px] leading-relaxed text-gray-400">
              {tree.join("\n")}
            </pre>
          )}
        </div>
      )}
    </div>
  );
}
