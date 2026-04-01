"use client";
import { useEffect } from "react";
import { createEventStream, type AgentEvent } from "@/lib/ws";
import { useRunStore } from "@/store/runStore";

export function useEventStream(runId: string | null) {
  const addEvent = useRunStore((s) => s.addEvent);
  const updateTaskStatus = useRunStore((s) => s.updateTaskStatus);

  useEffect(() => {
    if (!runId) return;
    const cleanup = createEventStream(runId, (event: AgentEvent) => {
      addEvent(event);
      if (event.event_type === "task.started" && event.task_id) {
        updateTaskStatus(event.task_id, "running");
      }
      if (event.event_type === "task.completed" && event.task_id) {
        updateTaskStatus(event.task_id, "completed");
      }
      if (event.event_type === "task.failed" && event.task_id) {
        updateTaskStatus(event.task_id, "failed");
      }
    });
    return cleanup;
  }, [runId, addEvent, updateTaskStatus]);
}
