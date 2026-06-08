"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Bot, Loader2, User } from "lucide-react";
import { ChatMessage as ChatMessageType } from "@/lib/types";
import CardRenderer from "./cards/CardRenderer";

const TOOL_LABEL: Record<string, string> = {
  clone_and_analyze_repo: "Cloning and analyzing repository…",
  generate_architecture_diagram: "Generating architecture diagram…",
  generate_openapi_spec: "Generating OpenAPI spec…",
  generate_service_dependency_map: "Mapping service dependencies…",
  generate_sequence_diagram: "Drawing sequence diagram…",
  analyze_impact: "Running impact analysis…",
  confluence_lookup: "Searching Confluence…",
  get_splunk_logs: "Querying Splunk…",
  get_dynatrace_health: "Checking Dynatrace…",
};

export default function ChatMessage({ message }: { message: ChatMessageType }) {
  const isUser = message.role === "user";

  return (
    <div className={`flex animate-fadeUp gap-3 ${isUser ? "flex-row-reverse" : ""}`}>
      <div
        className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${
          isUser ? "bg-accent/20 text-accent2" : "bg-panel text-accent"
        }`}
      >
        {isUser ? <User className="h-4 w-4" /> : <Bot className="h-4 w-4" />}
      </div>

      <div className={`flex min-w-0 max-w-[85%] flex-col gap-2 ${isUser ? "items-end" : ""}`}>
        {message.content && (
          <div
            className={`rounded-2xl px-4 py-2.5 text-sm ${
              isUser
                ? "bg-accent text-white"
                : "border border-border bg-panel text-gray-200"
            }`}
          >
            {isUser ? (
              <p className="whitespace-pre-wrap">{message.content}</p>
            ) : (
              <div className="prose-chat">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {message.content}
                </ReactMarkdown>
              </div>
            )}
          </div>
        )}

        {message.status && (
          <div className="flex items-center gap-2 rounded-xl border border-border bg-panel2 px-3 py-2 text-xs text-gray-400">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-accent2" />
            {TOOL_LABEL[message.status] || "Working…"}
          </div>
        )}

        {message.pending && !message.status && !message.content && (
          <div className="flex items-center gap-1.5 rounded-2xl border border-border bg-panel px-4 py-3">
            <span className="h-2 w-2 animate-pulseDot rounded-full bg-accent2" />
            <span className="h-2 w-2 animate-pulseDot rounded-full bg-accent2 [animation-delay:0.2s]" />
            <span className="h-2 w-2 animate-pulseDot rounded-full bg-accent2 [animation-delay:0.4s]" />
          </div>
        )}

        {message.cards?.map((card, i) => (
          <div key={i} className="w-full">
            <CardRenderer card={card} />
          </div>
        ))}
      </div>
    </div>
  );
}
