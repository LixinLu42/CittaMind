"use client";

import { useEffect, useState } from "react";
import { Send, Sparkles } from "lucide-react";
import { api, type ToolTrace } from "../lib/api";
import type { AppCopy } from "../lib/i18n";

type ChatMessage = {
  role: "user" | "agent";
  content: string;
};

export function ChatPanel({ copy, onTraces }: { copy: AppCopy; onTraces: (traces: ToolTrace[]) => void }) {
  const [message, setMessage] = useState<string>(copy.chat.starter);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "agent",
      content: copy.chat.initial
    }
  ]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setMessage((current) => (current ? current : copy.chat.starter));
    setMessages((current) => {
      if (current.length === 1 && current[0].role === "agent") {
        return [{ role: "agent", content: copy.chat.initial }];
      }
      return current;
    });
  }, [copy]);

  const send = async () => {
    const trimmed = message.trim();
    if (!trimmed || loading) return;
    setLoading(true);
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setMessage("");
    try {
      const response = await api.chat(trimmed);
      setMessages((current) => [...current, { role: "agent", content: copy.chat.agentCompleted(response.task_id) }]);
      onTraces(response.tool_traces);
    } catch {
      setMessages((current) => [...current, { role: "agent", content: copy.chat.backendDown }]);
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
          <h2>{copy.chat.title}</h2>
        </div>
        <span className="tag">{loading ? copy.chat.running : copy.chat.ready}</span>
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
            aria-label={copy.chat.inputLabel}
          />
          <div className="button-row">
            <button className="primary-button" onClick={send} disabled={loading} type="button">
              <Send aria-hidden="true" size={16} />
              {copy.chat.send}
            </button>
          </div>
        </div>
      </div>
    </section>
  );
}
