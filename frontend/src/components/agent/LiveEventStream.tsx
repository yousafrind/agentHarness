"use client";
import { useRunStore } from "@/store/runStore";
import { useEventStream } from "@/hooks/useEventStream";
import type { AgentEvent } from "@/lib/ws";

const EVENT_COLORS: Record<string, string> = {
  "run.started": "text-blue-500",
  "run.completed": "text-green-600",
  "run.failed": "text-red-500",
  "run.refining": "text-yellow-500",
  "task.planned": "text-blue-400",
  "task.started": "text-indigo-500",
  "task.completed": "text-green-500",
  "task.failed": "text-red-400",
  "tool.invoked": "text-purple-500",
};

function EventRow({ event }: { event: AgentEvent }) {
  const color = EVENT_COLORS[event.event_type] ?? "text-muted-foreground";
  const time = new Date(event.timestamp).toLocaleTimeString();
  return (
    <div className="flex gap-3 text-xs font-mono py-0.5">
      <span className="text-muted-foreground shrink-0">{time}</span>
      <span className={`shrink-0 w-36 ${color}`}>{event.event_type}</span>
      <span className="text-foreground truncate">
        {(event.payload as { title?: string; observation?: string; summary?: string; error?: string })?.title ??
          (event.payload as { observation?: string })?.observation ??
          (event.payload as { summary?: string })?.summary ??
          (event.payload as { error?: string })?.error ??
          ""}
      </span>
      {event.replayed && (
        <span className="text-muted-foreground text-[10px]">(replayed)</span>
      )}
    </div>
  );
}

export function LiveEventStream({ runId }: { runId: string }) {
  useEventStream(runId);
  const events = useRunStore((s) => s.events);

  return (
    <div className="border rounded-lg bg-muted/30 p-3 h-64 overflow-y-auto space-y-0.5">
      {events.length === 0 && (
        <p className="text-xs text-muted-foreground">Waiting for events...</p>
      )}
      {events.map((e) => (
        <EventRow key={e.event_id} event={e} />
      ))}
    </div>
  );
}
