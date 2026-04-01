import { create } from "zustand";
import type { AgentEvent } from "@/lib/ws";
import type { Run, TaskNode } from "@/lib/api";

interface RunStore {
  activeRunId: string | null;
  events: AgentEvent[];
  tasks: TaskNode[];
  run: Run | null;
  setActiveRun: (run: Run) => void;
  addEvent: (event: AgentEvent) => void;
  setTasks: (tasks: TaskNode[]) => void;
  updateTaskStatus: (taskId: string, status: TaskNode["status"]) => void;
  reset: () => void;
}

export const useRunStore = create<RunStore>((set) => ({
  activeRunId: null,
  events: [],
  tasks: [],
  run: null,
  setActiveRun: (run) => set({ activeRunId: run.id, run }),
  addEvent: (event) => set((s) => ({ events: [...s.events, event] })),
  setTasks: (tasks) => set({ tasks }),
  updateTaskStatus: (taskId, status) =>
    set((s) => ({
      tasks: s.tasks.map((t) => (t.id === taskId ? { ...t, status } : t)),
    })),
  reset: () => set({ activeRunId: null, events: [], tasks: [], run: null }),
}));
