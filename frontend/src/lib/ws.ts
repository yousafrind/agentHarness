import { createClient } from "@/lib/supabase/client";

export type AgentEvent = {
  event_id: string;
  event_type: string;
  run_id: string;
  task_id?: string;
  payload: Record<string, unknown>;
  timestamp: string;
  replayed?: boolean;
};

type EventHandler = (event: AgentEvent) => void;

export function createEventStream(runId: string, onEvent: EventHandler): () => void {
  const wsUrl = (process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/v1/ws").replace(/\/$/, "");
  const ws = new WebSocket(`${wsUrl}/runs/${runId}`);

  ws.onopen = async () => {
    const supabase = createClient();
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token ?? "";
    ws.send(JSON.stringify({ token }));
  };

  ws.onmessage = (e) => {
    try {
      const event: AgentEvent = JSON.parse(e.data);
      onEvent(event);
    } catch {}
  };

  ws.onerror = (e) => console.error("WebSocket error", e);

  return () => {
    if (ws.readyState === WebSocket.OPEN) ws.close();
  };
}
