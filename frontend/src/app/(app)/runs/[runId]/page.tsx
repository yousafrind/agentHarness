"use client";
import { use, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useRunStore } from "@/store/runStore";
import { LiveEventStream } from "@/components/agent/LiveEventStream";
import { TaskGraphView } from "@/components/agent/TaskGraph";

const STATUS_BADGE: Record<string, string> = {
  queued: "bg-gray-100 text-gray-700",
  planning: "bg-blue-100 text-blue-700",
  executing: "bg-indigo-100 text-indigo-700",
  refining: "bg-yellow-100 text-yellow-700",
  completed: "bg-green-100 text-green-700",
  failed: "bg-red-100 text-red-700",
};

export default function RunDetailPage({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = use(params);
  const setTasks = useRunStore((s) => s.setTasks);
  const tasks = useRunStore((s) => s.tasks);

  const { data: run } = useQuery({
    queryKey: ["run", runId],
    queryFn: () => api.runs.get(runId),
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status && ["completed", "failed"].includes(status) ? false : 3000;
    },
  });

  const { data: taskData } = useQuery({
    queryKey: ["tasks", runId],
    queryFn: () => api.runs.tasks(runId),
    refetchInterval: 3000,
  });

  useEffect(() => {
    if (taskData) setTasks(taskData);
  }, [taskData, setTasks]);

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-start justify-between">
        <div>
          <h1 className="text-xl font-bold">{run?.title || "Agent Run"}</h1>
          <p className="text-sm text-muted-foreground mt-0.5 max-w-xl">{run?.prompt}</p>
        </div>
        {run && (
          <span className={`px-2 py-1 rounded text-xs font-medium ${STATUS_BADGE[run.status] ?? ""}`}>
            {run.status}
          </span>
        )}
      </div>

      {run?.result_summary && (
        <div className="border rounded-lg p-4 bg-muted/30">
          <p className="text-sm font-medium mb-1">Result Summary</p>
          <p className="text-sm text-muted-foreground">{run.result_summary}</p>
        </div>
      )}

      <div className="space-y-2">
        <h2 className="font-semibold text-sm">Task Graph</h2>
        <TaskGraphView tasks={tasks} />
      </div>

      <div className="space-y-2">
        <h2 className="font-semibold text-sm">Live Events</h2>
        <LiveEventStream runId={runId} />
      </div>

      {tasks.length > 0 && (
        <div className="space-y-2">
          <h2 className="font-semibold text-sm">Tasks</h2>
          <div className="border rounded-lg divide-y">
            {[...tasks].sort((a, b) => a.execution_order - b.execution_order).map((task) => (
              <div key={task.id} className="px-4 py-3 flex items-start gap-3">
                <span className={`mt-0.5 w-2 h-2 rounded-full shrink-0 ${
                  task.status === "completed" ? "bg-green-500" :
                  task.status === "failed" ? "bg-red-500" :
                  task.status === "running" ? "bg-blue-500" : "bg-gray-300"
                }`} />
                <div className="min-w-0">
                  <p className="text-sm font-medium">{task.title}</p>
                  {task.observation && (
                    <p className="text-xs text-muted-foreground mt-0.5 line-clamp-2">{task.observation}</p>
                  )}
                </div>
                <span className="text-xs text-muted-foreground shrink-0 mt-0.5">{task.tool_name ?? "llm"}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
