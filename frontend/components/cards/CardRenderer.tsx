"use client";

import { GitFork, ListTree, Network } from "lucide-react";
import { Card } from "@/lib/types";
import MermaidDiagram from "@/components/MermaidDiagram";
import RepoCard from "./RepoCard";
import LogViewer from "./LogViewer";
import ConfluenceCard from "./ConfluenceCard";
import DynatraceCard from "./DynatraceCard";
import OpenApiCard from "./OpenApiCard";
import ImpactCard from "./ImpactCard";

function DiagramCard({
  title,
  icon,
  code,
}: {
  title: string;
  icon: React.ReactNode;
  code: string;
}) {
  return (
    <div className="rounded-xl border border-border bg-panel2 p-4">
      <div className="mb-3 flex items-center gap-2">
        {icon}
        <h3 className="font-semibold text-gray-100">{title}</h3>
      </div>
      <MermaidDiagram code={code} />
    </div>
  );
}

export default function CardRenderer({ card }: { card: Card }) {
  switch (card.type) {
    case "repo":
      return <RepoCard data={card.data} tree={card.tree} />;
    case "diagram":
      return (
        <DiagramCard
          title={`Architecture — ${card.data.name}`}
          icon={<Network className="h-5 w-5 text-accent" />}
          code={card.data.mermaid}
        />
      );
    case "dependency":
      return (
        <DiagramCard
          title={`Service Dependencies — ${card.data.name}`}
          icon={<GitFork className="h-5 w-5 text-accent2" />}
          code={card.data.mermaid}
        />
      );
    case "sequence":
      return (
        <DiagramCard
          title={`Sequence — ${card.data.flow}`}
          icon={<ListTree className="h-5 w-5 text-accent" />}
          code={card.data.mermaid}
        />
      );
    case "openapi":
      return <OpenApiCard data={card.data} />;
    case "impact":
      return <ImpactCard data={card.data} />;
    case "confluence":
      return <ConfluenceCard data={card.data} />;
    case "splunk":
      return <LogViewer data={card.data} />;
    case "dynatrace":
      return <DynatraceCard data={card.data} />;
    default:
      return null;
  }
}
