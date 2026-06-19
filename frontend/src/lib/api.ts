const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://127.0.0.1:8100";

export type HealthResponse = {
  status: string;
  service: string;
  version: string;
  live_engine_available: boolean;
  engine_mode: string;
  runtime_mode: string;
};

export type Capability = {
  id: string;
  name: string;
  description: string;
  engine: string;
  mode: string;
};

export type ToolTrace = {
  id: string;
  tool: string;
  status: string;
  input_summary: string;
  output_summary: string;
  duration_ms: number;
  mode: string;
};

export type ChatResponse = {
  answer: string;
  task_id: string;
  session_id: string;
  tool_traces: ToolTrace[];
  engine_mode: string;
  runtime_mode: string;
};

export type Task = {
  id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
  summary: string;
  tool_traces: ToolTrace[];
};

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    }
  });
  if (!response.ok) {
    throw new Error(`API request failed: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  capabilities: () => request<{ capabilities: Capability[] }>("/api/capabilities"),
  tasks: () => request<{ tasks: Task[] }>("/api/tasks"),
  chat: (message: string) =>
    request<ChatResponse>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ message })
    }),
  runCapability: (capability: string, prompt: string) =>
    request<{ tool_traces: ToolTrace[]; result: Record<string, unknown>; mode: string }>(`/api/capability/${capability}`, {
      method: "POST",
      body: JSON.stringify({ prompt, use_live_engine: false })
    }),
  webResearch: (query: string) =>
    request<{ tool_traces: ToolTrace[]; results: Array<Record<string, unknown>> }>("/api/research/web", {
      method: "POST",
      body: JSON.stringify({ query, use_live_engine: false })
    })
};
