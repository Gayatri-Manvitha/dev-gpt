"use client";

import { BookOpen, ExternalLink } from "lucide-react";

interface ConfluenceResult {
  title: string;
  space: string;
  url: string;
  excerpt: string;
}

interface ConfluenceData {
  is_mock: boolean;
  query: string;
  results: ConfluenceResult[];
}

export default function ConfluenceCard({ data }: { data: ConfluenceData }) {
  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <BookOpen className="h-5 w-5 text-accent" />
        <h3 className="font-semibold text-gray-100">Confluence</h3>
        {data.is_mock && (
          <span className="rounded-full bg-amber-500/15 px-2 py-0.5 text-[10px] uppercase tracking-wide text-amber-400">
            mock
          </span>
        )}
        <span className="ml-auto text-xs text-gray-500">“{data.query}”</span>
      </div>

      <div className="mt-3 space-y-2.5">
        {data.results.map((r, i) => (
          <a
            key={i}
            href={r.url}
            target="_blank"
            rel="noreferrer"
            className="block rounded-lg border border-border bg-bg p-3 transition hover:border-accent/50"
          >
            <div className="flex items-center gap-2">
              <span className="rounded bg-panel px-1.5 py-0.5 text-[10px] text-gray-400">
                {r.space}
              </span>
              <span className="font-medium text-gray-200">{r.title}</span>
              <ExternalLink className="ml-auto h-3.5 w-3.5 text-gray-600" />
            </div>
            <p className="mt-1.5 text-sm leading-relaxed text-gray-400">{r.excerpt}</p>
          </a>
        ))}
      </div>
    </div>
  );
}
