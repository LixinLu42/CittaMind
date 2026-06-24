const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL ?? "";

export type HealthResponse = {
  status: string;
  service: string;
  version: string;
  live_engine_available: boolean;
  engine_mode: string;
  runtime_mode: string;
};

export type AuthSession = {
  authenticated: boolean;
  username?: string | null;
};

export type Capability = {
  id: string;
  name: string;
  description: string;
  engine: string;
  mode: string;
};

export type ThinkingMode = "fast" | "auto" | "deep";

export type ToolTrace = {
  id: string;
  tool: string;
  status: "pending" | "running" | "success" | "error" | "mock";
  input_summary: string;
  output_summary: string;
  duration_ms: number;
  mode: string;
};

export type Attachment = {
  id: string;
  name: string;
  url: string;
  mime_type: string;
  size: number;
};

export type Artifact = {
  name: string;
  kind: "file" | "image" | "link" | "data";
  url: string;
  mime_type: string;
};

export type UsageQuota = {
  enabled: boolean;
  multiplier: number;
  points_limit_5h: number;
  points_used_5h: number;
  points_remaining_5h: number;
  points_limit_daily: number;
  points_used_daily: number;
  points_remaining_daily: number;
  points_limit_weekly: number;
  points_used_weekly: number;
  points_remaining_weekly: number;
  reset_at_5h: string;
  reset_at_daily: string;
  reset_at_weekly: string;
  feature_daily_limits: Record<string, number>;
  feature_daily_used: Record<string, number>;
};

export type ConversationMessage = {
  id: string;
  role: "user" | "agent";
  content: string;
  created_at: string;
  attachments: Attachment[];
  artifacts: Artifact[];
  task_id?: string | null;
};

export type Conversation = {
  id: string;
  title: string;
  project_id?: string | null;
  created_at: string;
  updated_at: string;
  messages: ConversationMessage[];
};

export type ConversationSummary = Omit<Conversation, "messages"> & { message_count: number };

export type ChatResponse = {
  answer: string;
  task_id: string;
  session_id: string;
  tool_traces: ToolTrace[];
  artifacts: Artifact[];
  engine_mode: string;
  runtime_mode: string;
  truncated: boolean;
  usage_quota?: UsageQuota | null;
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

type StreamHandlers = {
  onStatus?: (payload: { stage: string; status: string }) => void;
  onTrace?: (trace: ToolTrace) => void;
  onToken?: (content: string) => void;
  onComplete?: (response: ChatResponse) => void;
};

type ParsedSseFrame = {
  event: string;
  data: string;
};

function parseSseFrame(frame: string): ParsedSseFrame | null {
  let event = "message";
  const data: string[] = [];

  for (const line of frame.split(/\r?\n/)) {
    if (!line || line.startsWith(":")) continue;
    const separator = line.indexOf(":");
    const field = separator === -1 ? line : line.slice(0, separator);
    const value = separator === -1 ? "" : line.slice(separator + 1).replace(/^ /, "");
    if (field === "event") event = value.trim();
    if (field === "data") data.push(value);
  }

  if (!data.length) return null;
  return { event, data: data.join("\n") };
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    }
  });
  if (!response.ok) {
    const detail = await response.text().catch(() => "");
    throw new Error(detail || `API request failed: ${response.status}`);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

async function streamChat(
  payload: {
    message: string;
    session_id: string;
    project_id?: string | null;
    attachments?: Attachment[];
    capability_id?: string | null;
    thinking_mode?: ThinkingMode;
  },
  handlers: StreamHandlers,
  signal?: AbortSignal
): Promise<ChatResponse> {
  const response = await fetch(`${API_BASE}/api/chat/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
    credentials: "include"
  });
  if (!response.ok || !response.body) throw new Error(`Stream failed: ${response.status}`);

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let completed: ChatResponse | null = null;

  const handleFrame = (frame: string) => {
    const parsed = parseSseFrame(frame);
    if (!parsed) return;
    const payloadData = JSON.parse(parsed.data);
    if (parsed.event === "status") handlers.onStatus?.(payloadData);
    if (parsed.event === "trace") handlers.onTrace?.(payloadData);
    if (parsed.event === "token") handlers.onToken?.(payloadData.content ?? "");
    if (parsed.event === "complete") {
      completed = payloadData as ChatResponse;
      handlers.onComplete?.(completed);
    }
    if (parsed.event === "error") throw new Error(payloadData.message || "Stream failed");
  };

  while (true) {
    const { done, value } = await reader.read();
    buffer += decoder.decode(value, { stream: !done });
    const frames = buffer.split("\n\n");
    buffer = frames.pop() ?? "";

    for (const frame of frames) {
      handleFrame(frame);
    }
    if (done) break;
  }
  if (buffer.trim()) handleFrame(buffer);

  if (!completed) throw new Error("Stream ended before completion");
  return completed;
}

export const api = {
  health: () => request<HealthResponse>("/api/health"),
  authSession: () => request<AuthSession>("/api/auth/session"),
  login: (username: string, password: string) =>
    request<AuthSession>("/api/auth/login", { method: "POST", body: JSON.stringify({ username, password }) }),
  logout: () => request<void>("/api/auth/logout", { method: "POST" }),
  capabilities: () => request<{ capabilities: Capability[] }>("/api/capabilities"),
  usage: () => request<UsageQuota>("/api/usage"),
  tasks: () => request<{ tasks: Task[] }>("/api/tasks"),
  conversations: () => request<{ conversations: ConversationSummary[] }>("/api/conversations"),
  conversation: (sessionId: string) => request<Conversation>(`/api/conversations/${sessionId}`),
  createConversation: (title = "新对话") =>
    request<Conversation>("/api/conversations", { method: "POST", body: JSON.stringify({ title }) }),
  deleteConversation: (sessionId: string) =>
    request<void>(`/api/conversations/${sessionId}`, { method: "DELETE" }),
  renameConversation: (sessionId: string, title: string) =>
    request<Conversation>(`/api/conversations/${sessionId}`, {
      method: "PATCH",
      body: JSON.stringify({ title })
    }),
  appendMessage: (
    sessionId: string,
    message: Pick<ConversationMessage, "role" | "content"> &
      Partial<Pick<ConversationMessage, "attachments" | "artifacts" | "task_id">>
  ) =>
    request<Conversation>(`/api/conversations/${sessionId}/messages`, {
      method: "POST",
      body: JSON.stringify(message)
    }),
  streamChat,
  uploadAttachment: async (file: File): Promise<Attachment> => {
    const response = await fetch(`${API_BASE}/api/attachments`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": file.type || "application/octet-stream",
        "X-Filename": encodeURIComponent(file.name)
      },
      body: file
    });
    if (!response.ok) throw new Error(await response.text());
    return response.json() as Promise<Attachment>;
  }
};
