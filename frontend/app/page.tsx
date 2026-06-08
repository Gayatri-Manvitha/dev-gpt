"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Sparkles } from "lucide-react";
import Sidebar from "@/components/Sidebar";
import SettingsPanel from "@/components/SettingsPanel";
import ChatMessage from "@/components/ChatMessage";
import ChatInput from "@/components/ChatInput";
import { getHealth, streamChat } from "@/lib/api";
import { AgentEvent, ChatMessage as Msg, HealthInfo } from "@/lib/types";

function uid() {
  return Math.random().toString(36).slice(2) + Date.now().toString(36);
}

export default function Home() {
  const [sessionId, setSessionId] = useState<string>("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState<HealthInfo | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [splunkIndex, setSplunkIndex] = useState("app_prod");
  const [activeRepo, setActiveRepo] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setSessionId(uid());
    getHealth().then(setHealth);
    const saved = localStorage.getItem("splunkIndex");
    if (saved) setSplunkIndex(saved);
  }, []);

  useEffect(() => {
    localStorage.setItem("splunkIndex", splunkIndex);
  }, [splunkIndex]);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" });
  }, [messages]);

  const newChat = () => {
    abortRef.current?.abort();
    setMessages([]);
    setActiveRepo(null);
    setSessionId(uid());
    setBusy(false);
  };

  const send = useCallback(
    async (raw: string) => {
      if (busy) return;
      let text = raw;
      if (/correlation/i.test(text) && !/index/i.test(text) && splunkIndex) {
        text = `${text} in index ${splunkIndex}`;
      }

      const userMsg: Msg = { id: uid(), role: "user", content: text };
      const assistantId = uid();
      const assistantMsg: Msg = {
        id: assistantId,
        role: "assistant",
        pending: true,
        cards: [],
      };
      setMessages((m) => [...m, userMsg, assistantMsg]);
      setBusy(true);

      const controller = new AbortController();
      abortRef.current = controller;

      const update = (fn: (m: Msg) => Msg) =>
        setMessages((prev) => prev.map((m) => (m.id === assistantId ? fn(m) : m)));

      try {
        await streamChat(
          sessionId,
          text,
          (e: AgentEvent) => {
            if (e.type === "status") {
              update((m) => ({ ...m, status: e.tool, pending: true }));
            } else if (e.type === "card" && e.card) {
              if (e.card.type === "repo") setActiveRepo(e.card.data?.name ?? null);
              update((m) => ({ ...m, cards: [...(m.cards || []), e.card!], status: undefined }));
            } else if (e.type === "message") {
              update((m) => ({ ...m, content: e.content, status: undefined, pending: false }));
            } else if (e.type === "error") {
              update((m) => ({
                ...m,
                content: e.content,
                status: undefined,
                pending: false,
              }));
            }
          },
          controller.signal
        );
      } catch (err: any) {
        if (err?.name !== "AbortError") {
          update((m) => ({
            ...m,
            content: "Connection error. Is the backend running on port 8000?",
            pending: false,
            status: undefined,
          }));
        }
      } finally {
        update((m) => ({ ...m, pending: false, status: undefined }));
        setBusy(false);
        abortRef.current = null;
      }
    },
    [busy, sessionId, splunkIndex]
  );

  const stop = () => {
    abortRef.current?.abort();
    setBusy(false);
  };

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar
        health={health}
        activeRepo={activeRepo}
        onNewChat={newChat}
        onOpenSettings={() => setSettingsOpen(true)}
        onExample={send}
      />

      <main className="flex flex-1 flex-col">
        <div ref={scrollRef} className="flex-1 overflow-y-auto">
          <div className="mx-auto max-w-3xl px-4 py-6">
            {messages.length === 0 ? (
              <Welcome onExample={send} />
            ) : (
              <div className="space-y-6">
                {messages.map((m) => (
                  <ChatMessage key={m.id} message={m} />
                ))}
              </div>
            )}
          </div>
        </div>

        <ChatInput onSend={send} onStop={stop} busy={busy} />
      </main>

      <SettingsPanel
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        health={health}
        splunkIndex={splunkIndex}
        onSplunkIndexChange={setSplunkIndex}
      />
    </div>
  );
}

function Welcome({ onExample }: { onExample: (t: string) => void }) {
  const prompts = [
    "Clone https://github.com/pallets/flask and analyze it",
    "Generate the OpenAPI spec and dependency map",
    "Draw a sequence diagram for request handling",
    "What's the impact of changing the routing module?",
  ];
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-accent to-accent2 shadow-lg shadow-accent/30">
        <Sparkles className="h-8 w-8 text-white" />
      </div>
      <h2 className="mt-5 text-2xl font-semibold text-gray-100">
        Your Architecture Copilot
      </h2>
      <p className="mt-2 max-w-md text-sm text-gray-400">
        Give me a repository URL and I&apos;ll clone it, map its architecture, generate the
        OpenAPI spec, dependency and sequence diagrams, and run impact analysis. I can also
        pull business context and trace logs by correlation ID.
      </p>
      <div className="mt-6 grid w-full max-w-xl grid-cols-1 gap-2 sm:grid-cols-2">
        {prompts.map((p) => (
          <button
            key={p}
            onClick={() => onExample(p)}
            className="rounded-xl border border-border bg-panel/60 px-4 py-3 text-left text-sm text-gray-300 transition hover:border-accent/60 hover:bg-panel"
          >
            {p}
          </button>
        ))}
      </div>
    </div>
  );
}
