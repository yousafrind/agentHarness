"use client";
import { useMemo } from "react";
import { ReactFlow, Background, Controls, type Node, type Edge } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { TaskNode } from "@/lib/api";

const STATUS_COLORS: Record<string, string> = {
  pending: "#94a3b8",
  running: "#3b82f6",
  completed: "#22c55e",
  failed: "#ef4444",
  skipped: "#d1d5db",
};

function buildGraphElements(tasks: TaskNode[]): { nodes: Node[]; edges: Edge[] } {
  const nodeMap: Record<string, number> = {};
  tasks.forEach((t, i) => (nodeMap[t.id] = i));

  const nodes: Node[] = tasks.map((task, i) => ({
    id: task.id,
    position: { x: (task.execution_order % 4) * 200 + 50, y: Math.floor(task.execution_order / 4) * 120 + 50 },
    data: { label: task.title },
    style: {
      background: STATUS_COLORS[task.status] ?? "#94a3b8",
      color: "#fff",
      border: "none",
      borderRadius: 8,
      padding: "8px 12px",
      fontSize: 12,
      maxWidth: 160,
    },
  }));

  const edges: Edge[] = [];
  tasks.forEach((task) => {
    (task.depends_on ?? []).forEach((depId) => {
      edges.push({
        id: `${depId}->${task.id}`,
        source: depId,
        target: task.id,
        animated: task.status === "running",
      });
    });
  });

  return { nodes, edges };
}

export function TaskGraphView({ tasks }: { tasks: TaskNode[] }) {
  const { nodes, edges } = useMemo(() => buildGraphElements(tasks), [tasks]);

  if (tasks.length === 0) {
    return (
      <div className="border rounded-lg h-64 flex items-center justify-center text-sm text-muted-foreground">
        Task graph will appear after planning completes
      </div>
    );
  }

  return (
    <div className="border rounded-lg" style={{ height: 320 }}>
      <ReactFlow nodes={nodes} edges={edges} fitView>
        <Background />
        <Controls />
      </ReactFlow>
    </div>
  );
}
