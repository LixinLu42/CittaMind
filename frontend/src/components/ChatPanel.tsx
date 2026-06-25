"use client";

import { useEffect, useMemo, useRef, useState, type ChangeEvent, type DragEvent, type KeyboardEvent } from "react";
import {
  Bot,
  Check,
  ChevronDown,
  Clipboard,
  Code2,
  File as FileIcon,
  Image,
  LoaderCircle,
  Mic,
  Music,
  Paperclip,
  RefreshCcw,
  Search,
  Send,
  Sparkles,
  Square,
  Video,
  WandSparkles,
  Workflow,
  X
} from "lucide-react";
import { MarkdownContent } from "./MarkdownContent";
import {
  api,
  type Artifact,
  type Attachment,
  type Capability,
  type Conversation,
  type ConversationMessage,
  type ThinkingMode,
  type ToolTrace,
  type UsageQuota
} from "../lib/api";
import type { AppCopy, Locale } from "../lib/i18n";

type PendingAttachment = { id: string; file: File; preview?: string };

const createLocalId = () => {
  if (typeof globalThis.crypto?.randomUUID === "function") {
    return globalThis.crypto.randomUUID();
  }
  return `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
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
const capabilityCopyKey = (id: string): CapabilityCopyKey => id in capabilityIcons ? (id as CapabilityCopyKey) : "chat";

const optimisticMessage = (
  role: "user" | "agent",
  content: string,
  attachments: Attachment[] = [],
  artifacts: Artifact[] = []
): ConversationMessage => ({
  id: `local_${createLocalId()}`,
  role,
  content,
  created_at: new Date().toISOString(),
  attachments,
  artifacts
});

function AttachmentCards({ attachments }: { attachments: Attachment[] }) {
  if (!attachments.length) return null;
  return (
    <div className="attachment-grid">
      {attachments.map((attachment) => attachment.mime_type.startsWith("image/") ? (
        <a className="image-attachment" href={attachment.url} target="_blank" rel="noreferrer" key={attachment.id}>
          <img src={attachment.url} alt={attachment.name} />
          <span>{attachment.name}</span>
        </a>
      ) : (
        <a className="file-attachment" href={attachment.url} download={attachment.name} key={attachment.id}>
          <FileIcon size={17} />
          <span><strong>{attachment.name}</strong><small>{Math.max(1, Math.round(attachment.size / 1024))} KB</small></span>
        </a>
      ))}
    </div>
  );
}

function ArtifactCards({ artifacts }: { artifacts: Artifact[] }) {
  if (!artifacts.length) return null;
  return (
    <div className="artifact-grid message-artifacts">
      {artifacts.map((artifact, index) => <ArtifactCard artifact={artifact} key={`${artifact.url}-${index}`} />)}
    </div>
  );
}

function ArtifactCard({ artifact }: { artifact: Artifact }) {
  if (artifact.kind === "image") {
    return (
      <a className="image-attachment" href={artifact.url} target="_blank" rel="noreferrer">
        <img src={artifact.url} alt={artifact.name} />
        <span>{artifact.name}</span>
      </a>
    );
  }

  if (artifact.mime_type.startsWith("audio/")) {
    return (
      <div className="media-artifact audio-artifact">
        <audio controls src={artifact.url} preload="metadata" />
        <a href={artifact.url} download={artifact.name}><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></a>
      </div>
    );
  }

  if (artifact.mime_type.startsWith("video/")) {
    return (
      <div className="media-artifact video-artifact">
        <video controls src={artifact.url} preload="metadata" />
        <a href={artifact.url} download={artifact.name}><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></a>
      </div>
    );
  }

  return (
    <a href={artifact.url} target="_blank" rel="noreferrer" download={artifact.kind === "file" || artifact.kind === "data" ? artifact.name : undefined}>
      <FileIcon size={17} /><span><strong>{artifact.name}</strong><small>{artifact.mime_type}</small></span>
    </a>
  );
}

function formatMessageTime(value: string, locale: Locale): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "zh" ? "zh-CN" : "en-US", {
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function formatMessageTitle(value: string, locale: Locale): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale === "zh" ? "zh-CN" : "en-US", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
  }).format(date);
}

export function ChatPanel({
  locale,
  copy,
  capabilities,
  conversation,
  onEnsureConversation,
  onConversationUpdated,
  onTraces,
  onStage,
  onUsageQuota
}: {
  locale: Locale;
  copy: AppCopy;
  capabilities: Capability[];
  conversation: Conversation | null;
  onEnsureConversation: () => Promise<Conversation>;
  onConversationUpdated: (sessionId: string) => Promise<Conversation | null>;
  onTraces: (traces: ToolTrace[]) => void;
  onStage: (stage: string | null) => void;
  onUsageQuota?: (quota: UsageQuota) => void;
}) {
  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<ConversationMessage[]>(conversation?.messages ?? []);
  const [selectedCapabilityId, setSelectedCapabilityId] = useState("chat");
  const [thinkingMode, setThinkingMode] = useState<ThinkingMode>("auto");
  const [thinkingMenuOpen, setThinkingMenuOpen] = useState(false);
  const [toolsOpen, setToolsOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [pendingAttachments, setPendingAttachments] = useState<PendingAttachment[]>([]);
  const [dragging, setDragging] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const conversationRef = useRef<HTMLDivElement | null>(null);
  const thinkingMenuRef = useRef<HTMLDivElement | null>(null);
  const zh = locale === "zh";

  useEffect(() => setMessages(conversation?.messages ?? []), [conversation?.id, conversation?.updated_at]);
  useEffect(() => {
    const saved = window.localStorage.getItem("cittamind:thinking-mode");
    if (saved === "fast" || saved === "auto" || saved === "deep") setThinkingMode(saved);
  }, []);
  useEffect(() => {
    const node = conversationRef.current;
    if (node) node.scrollTo({ top: node.scrollHeight, behavior: "smooth" });
  }, [messages, loading]);
  useEffect(() => {
    if (!thinkingMenuOpen) return;
    const closeOnOutsidePress = (event: PointerEvent) => {
      if (!thinkingMenuRef.current?.contains(event.target as Node)) setThinkingMenuOpen(false);
    };
    document.addEventListener("pointerdown", closeOnOutsidePress);
    return () => document.removeEventListener("pointerdown", closeOnOutsidePress);
  }, [thinkingMenuOpen]);

  const changeThinkingMode = (mode: ThinkingMode) => {
    setThinkingMode(mode);
    setThinkingMenuOpen(false);
    window.localStorage.setItem("cittamind:thinking-mode", mode);
  };

  const selectedCapability = useMemo(
    () => capabilities.find((capability) => capability.id === selectedCapabilityId),
    [capabilities, selectedCapabilityId]
  );
  const capabilityId = selectedCapability?.id ?? "chat";
  const selectedKey = capabilityCopyKey(capabilityId);
  const SelectedIcon = capabilityIcons[capabilityId] ?? Bot;

  const queueFiles = (files: File[]) => {
    const accepted = files.filter((file) => file.size <= 15 * 1024 * 1024).slice(0, 4 - pendingAttachments.length);
    setPendingAttachments((current) => [
      ...current,
      ...accepted.map((file) => ({
        id: createLocalId(),
        file,
        preview: file.type.startsWith("image/") ? URL.createObjectURL(file) : undefined
      }))
    ]);
  };

  const removePending = (id: string) => {
    setPendingAttachments((current) => {
      const item = current.find((entry) => entry.id === id);
      if (item?.preview) URL.revokeObjectURL(item.preview);
      return current.filter((entry) => entry.id !== id);
    });
  };

  const updateAgentDraft = (id: string, content: string | ((current: string) => string)) => {
    setMessages((current) => current.map((item) => item.id === id
      ? { ...item, content: typeof content === "function" ? content(item.content) : content }
      : item));
  };

  const send = async (override?: string) => {
    const trimmed = (override ?? message).trim();
    if ((!trimmed && !pendingAttachments.length) || loading) return;

    setLoading(true);
    setToolsOpen(false);
    setThinkingMenuOpen(false);
    onTraces([]);
    onStage("planning");
    const controller = new AbortController();
    abortRef.current = controller;
    let activeConversation: Conversation | null = null;
    let previousMessageCount = 0;
    const syncConversation = async () => {
      if (!activeConversation) return null;
      return onConversationUpdated(activeConversation.id);
    };
    const hasRecoveredAssistant = (synced: Conversation | null) => Boolean(
      synced?.messages.slice(previousMessageCount).some((item) =>
        item.role === "agent" && Boolean(item.content || item.artifacts?.length)
      )
    );

    try {
      activeConversation = conversation ?? await onEnsureConversation();
      previousMessageCount = activeConversation.messages.length;
      const attachments = await Promise.all(pendingAttachments.map((item) => api.uploadAttachment(item.file)));
      pendingAttachments.forEach((item) => item.preview && URL.revokeObjectURL(item.preview));
      setPendingAttachments([]);
      setMessage("");

      const prompt = trimmed || (zh ? "请分析附件内容。" : "Please analyze the attachments.");
      const userEntry = optimisticMessage("user", prompt, attachments);
      const agentEntry = optimisticMessage("agent", "");
      setMessages((current) => [...current, userEntry, agentEntry]);

      const streamTraces: ToolTrace[] = [];
      await api.streamChat(
        {
          message: prompt,
          session_id: activeConversation.id,
          project_id: activeConversation.project_id,
          attachments,
          capability_id: capabilityId,
          thinking_mode: thinkingMode
        },
        {
          onStatus: ({ stage }) => onStage(stage),
          onTrace: (trace) => {
            streamTraces.push(trace);
            onTraces([...streamTraces]);
          },
          onToken: (content) => updateAgentDraft(agentEntry.id, (current) => current + content),
          onComplete: (response) => {
            updateAgentDraft(agentEntry.id, response.answer);
            setMessages((current) => current.map((item) => item.id === agentEntry.id ? { ...item, artifacts: response.artifacts } : item));
            onTraces(response.tool_traces);
            if (response.usage_quota) onUsageQuota?.(response.usage_quota);
          }
        },
        controller.signal
      );

      await syncConversation();
    } catch (error) {
      if ((error as Error).name !== "AbortError") {
        let synced: Conversation | null = null;
        try {
          synced = await syncConversation();
        } catch {
          synced = null;
        }

        if (!hasRecoveredAssistant(synced)) {
          const errorMessage = error instanceof Error ? error.message : "";
          const quotaLimited = /额度|quota/i.test(errorMessage);
          const content = quotaLimited ? errorMessage : `${copy.chat.backendDown}\n\n${errorMessage}`.trim();
          setMessages((current) => current.some((item) => item.role === "agent" && !item.content)
            ? current.map((item) => item.role === "agent" && !item.content ? { ...item, content } : item)
            : [...current, optimisticMessage("agent", content)]);
        }
      }
    } finally {
      abortRef.current = null;
      setLoading(false);
      onStage(null);
    }
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      void send();
    }
  };

  const handleFiles = (event: ChangeEvent<HTMLInputElement>) => {
    queueFiles(Array.from(event.target.files ?? []));
    event.target.value = "";
  };

  const handleDrop = (event: DragEvent) => {
    event.preventDefault();
    setDragging(false);
    queueFiles(Array.from(event.dataTransfer.files));
  };

  const lastUserMessage = [...messages].reverse().find((item) => item.role === "user");

  return (
    <section className="chat-workspace" aria-label={copy.chat.title} onDragEnter={() => setDragging(true)}>
      {dragging ? (
        <div className="drop-overlay" onDragOver={(event) => event.preventDefault()} onDragLeave={() => setDragging(false)} onDrop={handleDrop}>
          <Paperclip size={24} /><strong>{zh ? "松开以上传文件" : "Drop files to attach"}</strong><span>{zh ? "单个文件最大 15 MB" : "15 MB maximum per file"}</span>
        </div>
      ) : null}

      <div className="conversation" ref={conversationRef} role="log" aria-live="polite">
        {messages.length === 0 ? (
          <div className="chat-welcome">
            <div className="welcome-mark"><Sparkles aria-hidden="true" size={23} /></div>
            <h1>{copy.header.title}</h1>
            <p>{copy.chat.initial}</p>
            <div className="starter-grid">
              {copy.chat.starters.map((starter) => (
                <button key={starter.title} type="button" onClick={() => void send(starter.prompt)}>
                  <span>{starter.title}</span><small>{starter.description}</small>
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="message-list">
            {messages.map((item, index) => (
              <article className={`chat-message ${item.role}`} key={item.id}>
                {item.role === "agent" ? <span className="message-avatar" aria-hidden="true"><Sparkles size={16} /></span> : null}
                <div className="message-body">
                  <AttachmentCards attachments={item.attachments ?? []} />
                  {item.content ? <MarkdownContent content={item.content} /> : loading && item.role === "agent" ? <div className="loading-message"><LoaderCircle size={17} />{copy.chat.running}</div> : null}
                  <ArtifactCards artifacts={item.artifacts ?? []} />
                  <time className="message-time" dateTime={item.created_at} title={formatMessageTitle(item.created_at, locale)}>
                    {formatMessageTime(item.created_at, locale)}
                  </time>
                  {item.role === "agent" && item.content ? (
                    <div className="message-actions">
                      <button type="button" onClick={() => void navigator.clipboard.writeText(item.content)} title={zh ? "复制" : "Copy"}><Clipboard size={14} /></button>
                      {index === messages.length - 1 && lastUserMessage ? <button type="button" onClick={() => void send(lastUserMessage.content)} title={zh ? "重新生成" : "Regenerate"}><RefreshCcw size={14} /></button> : null}
                    </div>
                  ) : null}
                </div>
              </article>
            ))}
          </div>
        )}
      </div>

      <div className="composer-zone">
        <div className="composer-wrap">
          {toolsOpen ? (
            <div className="tool-popover" role="dialog" aria-label={copy.capabilities.title}>
              <div className="tool-popover-header"><strong>{copy.capabilities.title}</strong><button className="icon-button quiet" onClick={() => setToolsOpen(false)} aria-label={copy.common.close}><X size={17} /></button></div>
              <div className="tool-options">
                {capabilities.map((capability) => {
                  const Icon = capabilityIcons[capability.id] ?? Bot;
                  const key = capabilityCopyKey(capability.id);
                  const selected = capability.id === capabilityId;
                  return (
                    <button className={`tool-option ${selected ? "selected" : ""}`} type="button" key={capability.id} onClick={() => { setSelectedCapabilityId(capability.id); setToolsOpen(false); }}>
                      <span className="tool-icon"><Icon size={18} /></span>
                      <span><strong>{copy.capabilities.names[key]}</strong><small>{copy.capabilities.descriptions[key]}</small></span>
                      {selected ? <Check className="tool-check" size={15} /> : null}
                    </button>
                  );
                })}
              </div>
            </div>
          ) : null}

          {pendingAttachments.length ? (
            <div className="pending-attachments">
              {pendingAttachments.map((item) => <div key={item.id}>{item.preview ? <img src={item.preview} alt="" /> : <FileIcon size={17} />}<span>{item.file.name}</span><button onClick={() => removePending(item.id)} aria-label={zh ? "移除附件" : "Remove attachment"}><X size={13} /></button></div>)}
            </div>
          ) : null}

          <div className="composer-shell">
            <textarea
              rows={1}
              value={message}
              placeholder={copy.chat.placeholder}
              onChange={(event) => {
                setMessage(event.target.value);
                event.target.style.height = "auto";
                event.target.style.height = `${Math.min(event.target.scrollHeight, 180)}px`;
              }}
              onKeyDown={handleKeyDown}
              aria-label={copy.chat.inputLabel}
            />
            <div className="composer-toolbar">
              <div className="composer-tools">
                <input ref={fileInputRef} type="file" multiple hidden onChange={handleFiles} />
                <button className="icon-button" type="button" onClick={() => fileInputRef.current?.click()} title={zh ? "上传文件" : "Attach files"}><Paperclip size={18} /></button>
                <button className="capability-chip" type="button" onClick={() => { setThinkingMenuOpen(false); setToolsOpen(!toolsOpen); }} aria-expanded={toolsOpen}><SelectedIcon size={15} /><span>{copy.capabilities.names[selectedKey]}</span></button>
                <div className="thinking-select" ref={thinkingMenuRef}>
                  <button
                    aria-expanded={thinkingMenuOpen}
                    aria-haspopup="menu"
                    className="thinking-trigger"
                    disabled={loading}
                    onClick={() => { setToolsOpen(false); setThinkingMenuOpen((open) => !open); }}
                    title={zh ? "思考模式" : "Thinking mode"}
                    type="button"
                  >
                    <Sparkles size={14} />
                    <span>{copy.chat.thinkingModes[thinkingMode]}</span>
                    <ChevronDown size={14} />
                  </button>
                  {thinkingMenuOpen ? (
                    <div className="thinking-menu" role="menu" aria-label={zh ? "思考模式" : "Thinking mode"}>
                      {(["fast", "auto", "deep"] as const).map((mode) => (
                        <button
                          aria-checked={thinkingMode === mode}
                          className={thinkingMode === mode ? "selected" : ""}
                          key={mode}
                          onClick={() => changeThinkingMode(mode)}
                          role="menuitemradio"
                          type="button"
                        >
                          <span>{copy.chat.thinkingModes[mode]}</span>
                          {thinkingMode === mode ? <Check size={14} /> : null}
                        </button>
                      ))}
                    </div>
                  ) : null}
                </div>
              </div>
              <div className="composer-submit">
                <span>{zh ? "Enter 发送 · Shift+Enter 换行" : "Enter to send · Shift+Enter for new line"}</span>
                {loading ? (
                  <button className="stop-button" type="button" onClick={() => abortRef.current?.abort()} title={zh ? "停止生成" : "Stop"}><Square size={15} /></button>
                ) : (
                  <button className="send-button" onClick={() => void send()} disabled={!message.trim() && !pendingAttachments.length} type="button" title={copy.chat.send}><Send size={17} /></button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
