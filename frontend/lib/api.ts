import { AgentEvent, HealthInfo } from "./types";

export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

/**
 * Stream a chat turn. Calls onEvent for each agent event until the stream ends.
 * Uses fetch + ReadableStream to parse the SSE response.
 */
export async function streamChat(
  sessionId: string,
  message: string,
  onEvent: (e: AgentEvent) => void,
  signal?: AbortSignal
): Promise<void> {
  const resp = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, message }),
    signal,
  });

  if (!resp.ok || !resp.body) {
    throw new Error(`Chat request failed: ${resp.status}`);
  }

  const reader = resp.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });

    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() || "";

    for (const chunk of chunks) {
      const lines = chunk.split("\n");
      let eventName = "message";
      let dataStr = "";
      for (const line of lines) {
        if (line.startsWith("event:")) eventName = line.slice(6).trim();
        else if (line.startsWith("data:")) dataStr += line.slice(5).trim();
      }
      if (eventName === "done") return;
      if (!dataStr) continue;
      try {
        const parsed = JSON.parse(dataStr) as AgentEvent;
        onEvent(parsed);
      } catch {
        // ignore malformed chunk
      }
    }
  }
}

export async function getHealth(): Promise<HealthInfo | null> {
  try {
    const resp = await fetch(`${API_BASE}/api/health`);
    if (!resp.ok) return null;
    return (await resp.json()) as HealthInfo;
  } catch {
    return null;
  }
}
