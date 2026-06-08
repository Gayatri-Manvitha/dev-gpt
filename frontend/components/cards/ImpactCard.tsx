"use client";

import { useState } from "react";
import {
  ChevronDown,
  ChevronRight,
  FlaskConical,
  GitBranch,
  Target,
} from "lucide-react";

interface Reference {
  file: string;
  matches: { line: number; text: string }[];
}

interface ImpactData {
  target: string;
  summary: string;
  risk: string;
  affected_components: string[];
  downstream_services: string[];
  suggested_tests: string[];
  notes?: string[];
  references: Reference[];
  files_referencing: number;
  reference_count: number;
}

const RISK_COLOR: Record<string, string> = {
  low: "text-emerald-400 border-emerald-500/40 bg-emerald-500/10",
  medium: "text-amber-400 border-amber-500/40 bg-amber-500/10",
  high: "text-red-400 border-red-500/40 bg-red-500/10",
  unknown: "text-gray-400 border-gray-500/40 bg-gray-500/10",
};

export default function ImpactCard({ data }: { data: ImpactData }) {
  const [showRefs, setShowRefs] = useState(false);

  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="flex items-center gap-2">
        <Target className="h-5 w-5 text-accent" />
        <h3 className="font-semibold text-gray-100">Impact Analysis</h3>
        <span
          className={`ml-auto rounded-full border px-2 py-0.5 text-xs uppercase ${
            RISK_COLOR[data.risk] || RISK_COLOR.unknown
          }`}
        >
          {data.risk} risk
        </span>
      </div>
      <p className="mt-1 font-mono text-xs text-accent2">{data.target}</p>

      {data.summary && (
        <p className="mt-2 text-sm leading-relaxed text-gray-300">{data.summary}</p>
      )}

      <div className="mt-3 flex flex-wrap gap-3 text-xs text-gray-500">
        <span>{data.files_referencing} files referencing</span>
        <span>· {data.reference_count} references</span>
      </div>

      {data.affected_components?.length > 0 && (
        <Section title="Affected components" icon={<GitBranch className="h-4 w-4 text-amber-400" />}>
          <div className="flex flex-wrap gap-1.5">
            {data.affected_components.map((c, i) => (
              <span
                key={i}
                className="rounded-md border border-border bg-bg px-2 py-0.5 font-mono text-[11px] text-gray-300"
              >
                {c}
              </span>
            ))}
          </div>
        </Section>
      )}

      {data.downstream_services?.length > 0 && (
        <Section title="Downstream services">
          <div className="flex flex-wrap gap-1.5">
            {data.downstream_services.map((s, i) => (
              <span
                key={i}
                className="rounded-md border border-red-500/30 bg-red-500/5 px-2 py-0.5 text-[11px] text-red-300"
              >
                {s}
              </span>
            ))}
          </div>
        </Section>
      )}

      {data.suggested_tests?.length > 0 && (
        <Section title="Suggested tests" icon={<FlaskConical className="h-4 w-4 text-emerald-400" />}>
          <ul className="list-disc space-y-0.5 pl-4 text-sm text-gray-400">
            {data.suggested_tests.map((t, i) => (
              <li key={i}>{t}</li>
            ))}
          </ul>
        </Section>
      )}

      {data.references?.length > 0 && (
        <div className="mt-3">
          <button
            onClick={() => setShowRefs((s) => !s)}
            className="flex items-center gap-1 text-xs text-gray-400 hover:text-gray-200"
          >
            {showRefs ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            References
          </button>
          {showRefs && (
            <div className="mt-2 space-y-2">
              {data.references.map((ref, i) => (
                <div key={i} className="rounded-lg border border-border bg-bg p-2.5">
                  <p className="font-mono text-[11px] text-accent2">{ref.file}</p>
                  <div className="mt-1 space-y-0.5">
                    {ref.matches.map((m, j) => (
                      <div key={j} className="font-mono text-[11px] text-gray-500">
                        <span className="text-gray-600">{m.line}:</span> {m.text}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function Section({
  title,
  icon,
  children,
}: {
  title: string;
  icon?: React.ReactNode;
  children: React.ReactNode;
}) {
  return (
    <div className="mt-3">
      <div className="mb-1.5 flex items-center gap-1.5 text-[11px] uppercase tracking-wide text-gray-500">
        {icon}
        {title}
      </div>
      {children}
    </div>
  );
}
