"use client";

import { useEffect, useRef, useState } from "react";

let mermaidPromise: Promise<any> | null = null;

async function loadMermaid() {
  if (!mermaidPromise) {
    mermaidPromise = import("mermaid").then((m) => {
      m.default.initialize({
        startOnLoad: false,
        theme: "dark",
        securityLevel: "loose",
        themeVariables: {
          fontFamily: "Inter, sans-serif",
          primaryColor: "#1f2937",
          primaryTextColor: "#e5e7eb",
          primaryBorderColor: "#6366f1",
          lineColor: "#64748b",
          tertiaryColor: "#0e1420",
        },
      });
      return m.default;
    });
  }
  return mermaidPromise;
}

export default function MermaidDiagram({ code }: { code: string }) {
  const ref = useRef<HTMLDivElement>(null);
  const [error, setError] = useState<string | null>(null);
  const [svg, setSvg] = useState<string>("");

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const mermaid = await loadMermaid();
        const id = "mmd-" + Math.random().toString(36).slice(2);
        const { svg } = await mermaid.render(id, code);
        if (active) {
          setSvg(svg);
          setError(null);
        }
      } catch (e: any) {
        if (active) setError(e?.message || "Failed to render diagram");
      }
    })();
    return () => {
      active = false;
    };
  }, [code]);

  if (error) {
    return (
      <div className="rounded-lg border border-border bg-panel2 p-3">
        <p className="text-sm text-red-400">Could not render diagram.</p>
        <pre className="mt-2 overflow-x-auto text-xs text-gray-400">{code}</pre>
      </div>
    );
  }

  return (
    <div
      ref={ref}
      className="mermaid-container flex justify-center overflow-x-auto rounded-lg border border-border bg-panel2 p-4"
      dangerouslySetInnerHTML={{ __html: svg }}
    />
  );
}
