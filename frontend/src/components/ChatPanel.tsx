"use client";

import { useState } from "react";
import { Send, Sparkles } from "lucide-react";
import { api, type ToolTrace } from "../lib/api";

type ChatMessage = {
  role: "user" | "agent";
  content: string;
};

export function ChatPanel({ onTraces }: { onTraces: (traces: ToolTrace[]) => void }) {
  const [message, setMessage] = useState("Plan a local coding workflow and search the web research boundary.");
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "agent",
      content: "CittaMind is ready in local MVP mode. Send a task to see cc-mini, MiniMax, and tool traces."
    }
  ]);
  const [loading, setLoading] = useState(false);

  const send = async () => {
    const trimmed = message.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setMessage("");
    try {
      const response = await api.chat(trimmed);
      setMessages((current) => [...current, { role: "agent", content: response.answer }]);
      onTraces(response.tool_traces);
    } catch {
      setMessages((current) => [...current, { role: "agent", content: "Backend is not reachable yet." }]);
      onTraces([]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="panel chat-panel">
      <div className="panel-header">
        <div className="panel-title">
          <Sparkles aria-hidden="true" size={20} />
          <h2>Chat Panel</h2>
        </div>
        <span className="tag">{loading ? "Running" : "Ready"}</span>
      </div>
      <div className="panel-body">
        <div className="chat-log" aria-live="polite">
          {messages.map((item, index) => (
            <div className={`message ${item.role}`} key={`${item.role}-${index}`}>
              {item.content}
            </div>
          ))}
        </div>
        <div className="composer">
          <textarea
            rows={4}
            value={message}
            onChange={(event) => setMessage(event.target.value)}
            aria-label="Chat message"
          />
          <div className="button-row">
            <button className="primary-button" onClick={send} disabled={loading} type="button">
              <Send aria-hidden="true" size={16} />
              Send
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
