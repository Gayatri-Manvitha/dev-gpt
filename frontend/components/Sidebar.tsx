"use client";

import {
  Activity,
  BookOpen,
  FileJson,
  FolderGit2,
  GitFork,
  ListTree,
  Network,
  Plus,
  Settings,
  Target,
  Terminal,
} from "lucide-react";
import { HealthInfo } from "@/lib/types";

interface SidebarProps {
  health: HealthInfo | null;
  activeRepo: string | null;
  onNewChat: () => void;
  onOpenSettings: () => void;
  onExample: (text: string) => void;
}

const CAPABILITIES = [
  { icon: FolderGit2, label: "Clone & analyze repos" },
  { icon: Network, label: "Architecture diagrams" },
  { icon: FileJson, label: "OpenAPI spec" },
  { icon: GitFork, label: "Service dependency maps" },
  { icon: ListTree, label: "Sequence diagrams" },
  { icon: Target, label: "Change impact analysis" },
  { icon: BookOpen, label: "Business context (Confluence)" },
  { icon: Terminal, label: "Trace logs (Splunk)" },
  { icon: Activity, label: "Service health (Dynatrace)" },
];

const EXAMPLES = [
  "Clone https://github.com/tiangolo/fastapi and analyze it",
  "Generate the OpenAPI spec",
  "Show the service dependency map",
  "Draw a sequence diagram for user login",
  "What's the impact of changing AccountService?",
  "Get Splunk logs for correlation id abc-123 in index app_prod",
];

export default function Sidebar({
  health,
  activeRepo,
  onNewChat,
  onOpenSettings,
  onExample,
}: SidebarProps) {
  return (
    <aside className="flex h-full w-72 shrink-0 flex-col border-r border-border bg-panel2/60">
      <div className="flex items-center gap-2 px-4 py-4">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-accent to-accent2 font-bold text-white">
          dg
        </div>
        <div>
          <h1 className="font-semibold text-gray-100">dev-gpt</h1>
          <p className="text-[11px] text-gray-500">Developer Assistant</p>
        </div>
      </div>

      <div className="px-3">
        <button
          onClick={onNewChat}
          className="flex w-full items-center justify-center gap-2 rounded-xl border border-border bg-panel py-2 text-sm text-gray-200 transition hover:border-accent/60"
        >
          <Plus className="h-4 w-4" />
          New chat
        </button>
      </div>

      {activeRepo && (
        <div className="mx-3 mt-4 rounded-xl border border-accent/30 bg-accent/5 p-3">
          <p className="text-[11px] uppercase tracking-wide text-gray-500">Active repo</p>
          <div className="mt-1 flex items-center gap-2">
            <FolderGit2 className="h-4 w-4 text-accent2" />
            <span className="truncate text-sm text-gray-200">{activeRepo}</span>
          </div>
        </div>
      )}

      <div className="mt-5 px-4">
        <p className="text-[11px] uppercase tracking-wide text-gray-500">Capabilities</p>
        <ul className="mt-2 space-y-1.5">
          {CAPABILITIES.map((c) => (
            <li key={c.label} className="flex items-center gap-2 text-sm text-gray-400">
              <c.icon className="h-4 w-4 text-accent" />
              {c.label}
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-5 px-4">
        <p className="text-[11px] uppercase tracking-wide text-gray-500">Try an example</p>
        <ul className="mt-2 space-y-1.5">
          {EXAMPLES.map((ex) => (
            <li key={ex}>
              <button
                onClick={() => onExample(ex)}
                className="w-full rounded-lg border border-border bg-panel/50 px-2.5 py-1.5 text-left text-xs text-gray-400 transition hover:border-accent/50 hover:text-gray-200"
              >
                {ex}
              </button>
            </li>
          ))}
        </ul>
      </div>

      <div className="mt-auto border-t border-border p-3">
        {health && (
          <div className="mb-2 space-y-1 px-1 text-[11px] text-gray-500">
            <div className="flex items-center justify-between">
              <span>OpenAI</span>
              <span className={health.openai_configured ? "text-emerald-400" : "text-amber-400"}>
                {health.openai_configured ? "connected" : "no key"}
              </span>
            </div>
            {Object.entries(health.integrations).map(([k, v]) => (
              <div key={k} className="flex items-center justify-between">
                <span className="capitalize">{k}</span>
                <span className={v === "real" ? "text-emerald-400" : "text-amber-400"}>{v}</span>
              </div>
            ))}
          </div>
        )}
        <button
          onClick={onOpenSettings}
          className="flex w-full items-center gap-2 rounded-lg px-2 py-2 text-sm text-gray-400 transition hover:bg-panel hover:text-gray-200"
        >
          <Settings className="h-4 w-4" />
          Settings
        </button>
      </div>
    </aside>
  );
}
