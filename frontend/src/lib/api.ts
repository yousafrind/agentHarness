import { createClient } from "@/lib/supabase/client";

async function getToken(): Promise<string> {
  const supabase = createClient();
  const { data } = await supabase.auth.getSession();
  return data.session?.access_token ?? "";
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = await getToken();
  const res = await fetch(`/api/v1${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...options.headers,
    },
  });
  if (!res.ok) {
    const err = await res.text();
    throw new Error(err || res.statusText);
  }
  return res.json();
}

export const api = {
  runs: {
    list: () => request<{ runs: Run[] }>("/runs"),
    get: (id: string) => request<Run>(`/runs/${id}`),
    create: (payload: { prompt: string; title?: string; model?: string; skill_pack_ids?: string[] }) =>
      request<Run>("/runs", { method: "POST", body: JSON.stringify(payload) }),
    delete: (id: string) => request<void>(`/runs/${id}`, { method: "DELETE" }),
    tasks: (runId: string) => request<TaskNode[]>(`/runs/${runId}/tasks`),
  },
  artifacts: {
    list: (runId?: string) => request<Artifact[]>(`/artifacts${runId ? `?run_id=${runId}` : ""}`),
    get: (id: string) => request<Artifact>(`/artifacts/${id}`),
  },
  skills: {
    list: () => request<SkillPack[]>("/skills"),
    get: (id: string) => request<SkillPack>(`/skills/${id}`),
    create: (payload: { name: string; domain: string; description?: string }) =>
      request<SkillPack>("/skills", { method: "POST", body: JSON.stringify(payload) }),
  },
  admin: {
    usage: () => request<UsageSummary>("/admin/usage"),
  },
  tools: {
    list: () => request<{ tools: Tool[] }>("/tools"),
    models: () => request<{ models: string[] }>("/tools/models"),
  },
};

// Type definitions
export interface Run {
  id: string;
  tenant_id: string;
  user_id: string;
  title: string | null;
  prompt: string;
  status: "queued" | "planning" | "executing" | "refining" | "completed" | "failed";
  result_summary: string | null;
  error_message: string | null;
  model: string;
  skill_pack_ids: string[];
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface TaskNode {
  id: string;
  run_id: string;
  title: string;
  description: string | null;
  tool_name: string | null;
  tool_params: Record<string, unknown> | null;
  tool_result: Record<string, unknown> | null;
  observation: string | null;
  status: "pending" | "running" | "completed" | "failed" | "skipped";
  depends_on: string[];
  execution_order: number;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
}

export interface Artifact {
  id: string;
  run_id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  artifact_type: string;
  download_url: string | null;
  created_at: string;
}

export interface SkillPack {
  id: string;
  name: string;
  domain: string;
  version: string;
  description: string | null;
  index_content: string | null;
  is_public: boolean;
  created_at: string;
}

export interface UsageSummary {
  tenant_id: string;
  total_tokens_in: number;
  total_tokens_out: number;
  total_cost_usd: number;
  total_calls: number;
}

export interface Tool {
  name: string;
  description: string;
  param_schema: Record<string, unknown>;
}
