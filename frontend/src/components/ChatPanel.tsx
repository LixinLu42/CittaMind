"use client";

import { useMemo, useState, type KeyboardEvent } from "react";
import {
  Bot,
  Check,
  Code2,
  Image,
  LoaderCircle,
  Mic,
  Music,
  Plus,
  Search,
  Send,
  Sparkles,
  Video,
  WandSparkles,
  Workflow,
  X
} from "lucide-react";
import { api, type Capability, type ToolTrace } from "../lib/api";
import type { AppCopy } from "../lib/i18n";

type ChatMessage = {
  role: "user" | "agent";
  content: string;
};

const capabilityIcons: Record<string, typeof Bot> = {
  chat: Bot,
  vision: WandSparkles,
  image_generation: Image,
  video_generation: Video,
  speech: Mic,
  music: Music,
  coding_agent: Code2,
  project_automation: Workflow,
  web_research: Search
};

type CapabilityCopyKey = keyof AppCopy["capabilities"]["names"];

const capabilityCopyKey = (id: string): CapabilityCopyKey =>
  id in capabilityIcons ? (id as CapabilityCopyKey) : "chat";

export function ChatPanel({
  copy,
  capabilities,
  toolsOpen,
  onToolsOpenChange,
  onTraces
}: {
  copy: AppCopy;
  capabilities: Capability[];
  toolsOpen: boolean;
  onToolsOpenChange: (open: boolean) => void;
  onTraces: (traces: ToolTrace[]) => void;
}) {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [selectedCapabilityId, setSelectedCapabilityId] = useState("chat");
  const [loading, setLoading] = useState(false);

  const selectedCapability = useMemo(
    () => capabilities.find((capability) => capability.id === selectedCapabilityId),
    [capabilities, selectedCapabilityId]
  );
  const selectedKey = capabilityCopyKey(selectedCapability?.id ?? "chat");
  const SelectedIcon = capabilityIcons[selectedCapability?.id ?? "chat"] ?? Bot;

  const send = async () => {
    const trimmed = message.trim();
    if (!trimmed || loading) return;

    setLoading(true);
    setMessages((current) => [...current, { role: "user", content: trimmed }]);
    setMessage("");
    onToolsOpenChange(false);

    try {
      const capabilityId = selectedCapability?.id ?? "chat";
      const capabilityName = copy.capabilities.names[capabilityCopyKey(capabilityId)];

      if (capabilityId === "web_research") {
        const response = await api.webResearch(trimmed);
        setMessages((current) => [...current, { role: "agent", content: copy.chat.capabilityCompleted(capabilityName) }]);
        onTraces(response.tool_traces);
      } else if (capabilityId === "chat" || capabilityId === "coding_agent" || capabilityId === "project_automation") {
        const response = await api.chat(trimmed);
        setMessages((current) => [...current, { role: "agent", content: copy.chat.agentCompleted(response.task_id) }]);
        onTraces(response.tool_traces);
      } else {
        const response = await api.runCapability(capabilityId, trimmed);
        setMessages((current) => [...current, { role: "agent", content: copy.chat.capabilityCompleted(capabilityName) }]);
        onTraces(response.tool_traces);
      }
    } catch {
      setMessages((current) => [...current, { role: "agent", content: copy.chat.backendDown }]);
      onTraces([]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  };

  return (
    <section className="chat-workspace" aria-label={copy.chat.title}>
      <div className="conversation" aria-live="polite">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="welcome-mark">
              <Sparkles aria-hidden="true" size={24} />
            </div>
            <h1>{copy.header.title}</h1>
            <p>{copy.chat.initial}</p>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((item, index) => (
              <div className={`chat-message ${item.role}`} key={`${item.role}-${index}`}>
                {item.role === "agent" ? (
                  <span className="message-avatar" aria-hidden="true">
                    <Sparkles size={16} />
                  </span>
                ) : null}
                <div className="message-content">{item.content}</div>
              </div>
            ))}
            {loading ? (
              <div className="chat-message agent">
                <span className="message-avatar" aria-hidden="true">
                  <Sparkles size={16} />
                </span>
                <div className="message-content loading-message">
                  <LoaderCircle aria-hidden="true" size={17} />
                  {copy.chat.running}
                </div>
              </div>
            ) : null}
          </div>
        )}
      </div>

      <div className="composer-zone">
        <div className="composer-wrap">
          {toolsOpen ? (
            <div className="tool-popover" role="dialog" aria-label={copy.capabilities.title}>
              <div className="tool-popover-header">
                <strong>{copy.capabilities.title}</strong>
                <button
                  className="icon-button quiet"
                  type="button"
                  onClick={() => onToolsOpenChange(false)}
                  title={copy.common.close}
                  aria-label={copy.common.close}
                >
                  <X aria-hidden="true" size={17} />
                </button>
              </div>
              <div className="tool-options">
                {capabilities.length === 0 ? (
                  <p className="tool-empty">{copy.capabilities.empty}</p>
                ) : (
                  capabilities.map((capability) => {
                    const Icon = capabilityIcons[capability.id] ?? Bot;
                    const copyKey = capabilityCopyKey(capability.id);
                    const selected = capability.id === (selectedCapability?.id ?? "chat");
                    return (
                      <button
                        className={`tool-option ${selected ? "selected" : ""}`}
                        type="button"
                        key={capability.id}
                        aria-pressed={selected}
                        onClick={() => {
                          setSelectedCapabilityId(capability.id);
                          onToolsOpenChange(false);
                        }}
                      >
                        <span className="tool-icon">
                          <Icon aria-hidden="true" size={18} />
                        </span>
                        <span>{copy.capabilities.names[copyKey]}</span>
                        {selected ? <Check className="tool-check" aria-hidden="true" size={15} /> : null}
                      </button>
                    );
                  })
                )}
              </div>
            </div>
          ) : null}

          <div className="selected-tool">
            <SelectedIcon aria-hidden="true" size={15} />
            <span>{copy.capabilities.names[selectedKey]}</span>
          </div>

          <div className="composer-shell">
            <textarea
              rows={2}
              value={message}
              placeholder={copy.chat.placeholder}
              onChange={(event) => setMessage(event.target.value)}
              onKeyDown={handleKeyDown}
              aria-label={copy.chat.inputLabel}
            />
            <div className="composer-toolbar">
              <button
                className={`icon-button ${toolsOpen ? "active" : ""}`}
                type="button"
                onClick={() => onToolsOpenChange(!toolsOpen)}
                title={copy.chat.tools}
                aria-label={copy.chat.tools}
                aria-expanded={toolsOpen}
              >
                <Plus aria-hidden="true" size={19} />
              </button>
              <button
                className="send-button"
                onClick={() => void send()}
                disabled={loading || !message.trim()}
                type="button"
                title={copy.chat.send}
                aria-label={copy.chat.send}
              >
                {loading ? <LoaderCircle className="spinner" aria-hidden="true" size={18} /> : <Send aria-hidden="true" size={18} />}
              </button>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
