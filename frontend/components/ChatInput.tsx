"use client";

import { useRef, useState } from "react";
import { SendHorizonal, Square } from "lucide-react";

export default function ChatInput({
  onSend,
  onStop,
  busy,
}: {
  onSend: (text: string) => void;
  onStop: () => void;
  busy: boolean;
}) {
  const [value, setValue] = useState("");
  const taRef = useRef<HTMLTextAreaElement>(null);

  const submit = () => {
    const text = value.trim();
    if (!text || busy) return;
    onSend(text);
    setValue("");
    if (taRef.current) taRef.current.style.height = "auto";
  };

  const handleKey = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      submit();
    }
  };

  const autoGrow = () => {
    const ta = taRef.current;
    if (!ta) return;
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 180) + "px";
  };

  return (
    <div className="border-t border-border bg-panel2/80 p-4 backdrop-blur">
      <div className="mx-auto flex max-w-3xl items-end gap-2 rounded-2xl border border-border bg-panel p-2 focus-within:border-accent/60">
        <textarea
          ref={taRef}
          value={value}
          onChange={(e) => {
            setValue(e.target.value);
            autoGrow();
          }}
          onKeyDown={handleKey}
          rows={1}
          placeholder="Paste a repo URL, ask for an architecture diagram, or give a correlation ID + index…"
          className="max-h-44 flex-1 resize-none bg-transparent px-2 py-1.5 text-sm text-gray-200 outline-none placeholder:text-gray-600"
        />
        {busy ? (
          <button
            onClick={onStop}
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-red-500/90 text-white transition hover:bg-red-500"
            title="Stop"
          >
            <Square className="h-4 w-4" />
          </button>
        ) : (
          <button
            onClick={submit}
            disabled={!value.trim()}
            className="flex h-9 w-9 items-center justify-center rounded-xl bg-accent text-white transition hover:bg-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
            title="Send"
          >
            <SendHorizonal className="h-4 w-4" />
          </button>
        )}
      </div>
      <p className="mx-auto mt-2 max-w-3xl text-center text-[11px] text-gray-600">
        dev-gpt can clone repos, diagram architecture, pull Confluence docs, trace Splunk logs, and check Dynatrace.
      </p>
    </div>
  );
}
